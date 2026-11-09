import time
import networkx as nx
from .models import Router,Packet,IMPLICIT_NULL
class Network:
    def __init__(self):
        self.graph=nx.Graph()
        self.routers={}
        self.failed=set()
        self.ldp_messages=0
    def add_router(self,name,prefix):
        self.routers[name]=Router(name,prefix)
        self.graph.add_node(name)
    def add_link(self,a,b,cost):
        self.graph.add_edge(a,b,cost=cost)
    def active_graph(self):
        g=nx.Graph()
        g.add_nodes_from(self.graph.nodes)
        for a,b,d in self.graph.edges(data=True):
            if frozenset((a,b)) not in self.failed:
                g.add_edge(a,b,cost=d['cost'])
        return g
    def compute_routes(self):
        g=self.active_graph()
        for r in self.routers.values():
            r.routing_table={r.prefix:(None,0)}
            dist,paths=nx.single_source_dijkstra(g,r.name,weight='cost')
            for dest,path in paths.items():
                if dest!=r.name:
                    r.routing_table[self.routers[dest].prefix]=(path[1],dist[dest])
    def run_ldp(self):
        self.ldp_messages=0
        g=self.active_graph()
        for r in self.routers.values():
            r.reset_labels()
        for r in self.routers.values():
            for fec in r.routing_table:
                r.allocate_label(fec,fec==r.prefix)
        for r in self.routers.values():
            for nb in g.neighbors(r.name):
                for fec,label in r.local_labels.items():
                    self.routers[nb].bindings.setdefault(r.name,{})[fec]=label
                    self.ldp_messages+=1
        for r in self.routers.values():
            for fec,(nh,cost) in r.routing_table.items():
                if nh is None:
                    continue
                out=r.bindings.get(nh,{}).get(fec)
                if out is None:
                    continue
                if out==IMPLICIT_NULL:
                    r.ftn[fec]=('none',None,nh)
                    r.lfib[r.local_labels[fec]]=('pop',None,nh,fec)
                else:
                    r.ftn[fec]=('push',out,nh)
                    r.lfib[r.local_labels[fec]]=('swap',out,nh,fec)
    def converge(self):
        start=time.perf_counter()
        self.compute_routes()
        self.run_ldp()
        return {'ldp_messages':self.ldp_messages,'ms':round((time.perf_counter()-start)*1000,3)}
    def fail_link(self,a,b):
        self.failed.add(frozenset((a,b)))
        return self.converge()
    def restore_link(self,a,b):
        self.failed.discard(frozenset((a,b)))
        return self.converge()
    def send(self,src,dst_ip,mode='mpls',ttl=64):
        pkt=Packet(src,dst_ip,ttl)
        hops=[]
        counts={'ip':0,'label':0}
        current=src
        def result(delivered,reason,at=None):
            path=[h['router'] for h in hops]
            cost=sum(self.graph[a][b]['cost'] for a,b in zip(path,path[1:]))
            return {'delivered':delivered,'reason':reason,'expired':reason.startswith('TTL expired'),'mode':mode,'path':path,'cost':cost,'hops':hops,'ip_lookups':counts['ip'],'label_lookups':counts['label'],'dropped_at':at,'ttl_start':ttl}
        def expire(lookup):
            hops.append({'router':current,'action':'ttl-expired','lookup':lookup,'in_label':None,'out_label':None,'next_hop':None,'ttl':0})
            return result(False,'TTL expired at '+current,current)
        while True:
            r=self.routers[current]
            if pkt.labels:
                counts['label']+=1
                in_label=pkt.labels[-1]
                entry=r.lfib.get(in_label)
                if entry is None:
                    return result(False,'no label entry at '+current,current)
                if pkt.ttl<=1:
                    return expire('LABEL')
                action,out,nh,fec=entry
                if action=='swap':
                    pkt.labels[-1]=out
                else:
                    pkt.labels.pop()
                pkt.ttl-=1
                hops.append({'router':current,'action':action,'lookup':'LABEL','in_label':in_label,'out_label':out,'next_hop':nh,'ttl':pkt.ttl})
                current=nh
                continue
            counts['ip']+=1
            found=r.lookup_ip(dst_ip)
            if found is None:
                return result(False,'no route at '+current,current)
            fec,(nh,c)=found
            if nh is None:
                hops.append({'router':current,'action':'deliver','lookup':'IP','in_label':None,'out_label':None,'next_hop':None,'ttl':pkt.ttl})
                return result(True,'delivered')
            if pkt.ttl<=1:
                return expire('IP')
            pkt.ttl-=1
            action='ip-forward'
            out=None
            if mode=='mpls':
                f=r.ftn.get(fec)
                if f and f[0]=='push':
                    pkt.labels.append(f[1])
                    action='push'
                    out=f[1]
            hops.append({'router':current,'action':action,'lookup':'IP','in_label':None,'out_label':out,'next_hop':nh,'ttl':pkt.ttl})
            current=nh
    def traceroute(self,src,dst_ip,mode='mpls',max_ttl=30):
        probes=[]
        for t in range(1,max_ttl+1):
            r=self.send(src,dst_ip,mode,t)
            status='reached' if r['delivered'] else ('expired' if r['expired'] else 'failed')
            probes.append({'ttl':t,'status':status,'router':r['dropped_at'] or r['path'][-1],'path':r['path'],'reason':r['reason']})
            if status!='expired':
                break
        return probes
    def host_ip(self,name):
        return self.routers[name].prefix.split('/')[0].rsplit('.',1)[0]+'.5'
    def lookup_stats(self):
        groups={}
        unreachable=0
        total={'ip_only':0,'mpls_ip':0,'mpls_label':0}
        names=sorted(self.routers)
        for a in names:
            for b in names:
                if a==b:
                    continue
                dst=self.host_ip(b)
                i=self.send(a,dst,'ip')
                m=self.send(a,dst,'mpls')
                if not (i['delivered'] and m['delivered']):
                    unreachable+=1
                    continue
                g=groups.setdefault(len(i['path'])-1,{'pairs':0,'ip_only':0,'mpls_ip':0,'mpls_label':0})
                g['pairs']+=1
                g['ip_only']+=i['ip_lookups']
                g['mpls_ip']+=m['ip_lookups']
                g['mpls_label']+=m['label_lookups']
                total['ip_only']+=i['ip_lookups']
                total['mpls_ip']+=m['ip_lookups']
                total['mpls_label']+=m['label_lookups']
        rows=[{'hops':h,'pairs':g['pairs'],'ip_only':round(g['ip_only']/g['pairs'],2),'mpls_ip':round(g['mpls_ip']/g['pairs'],2),'mpls_label':round(g['mpls_label']/g['pairs'],2)} for h,g in sorted(groups.items())]
        pairs=sum(g['pairs'] for g in groups.values())
        avg_hops=round(sum(h*g['pairs'] for h,g in groups.items())/pairs,2) if pairs else 0
        saved=round(100*(total['ip_only']-total['mpls_ip'])/total['ip_only'],1) if total['ip_only'] else 0
        return {'rows':rows,'pairs':pairs,'unreachable':unreachable,'avg_hops':avg_hops,'totals':total,'ip_replaced_pct':saved,'routers':len(self.routers),'links':self.active_graph().number_of_edges()}
    def to_dict(self):
        return {'nodes':[{'id':n,'prefix':self.routers[n].prefix} for n in self.graph.nodes],'edges':[{'from':a,'to':b,'cost':d['cost'],'failed':frozenset((a,b)) in self.failed} for a,b,d in self.graph.edges(data=True)]}
    def router_info(self,name):
        r=self.routers[name]
        return {'name':name,'prefix':r.prefix,'routing_table':[{'fec':f,'next_hop':e[0],'cost':e[1]} for f,e in sorted(r.routing_table.items())],'lfib':[{'in_label':l,'action':e[0],'out_label':e[1],'next_hop':e[2],'fec':e[3]} for l,e in sorted(r.lfib.items())],'ftn':[{'fec':f,'action':e[0],'label':e[1],'next_hop':e[2]} for f,e in sorted(r.ftn.items())],'local_labels':r.local_labels}