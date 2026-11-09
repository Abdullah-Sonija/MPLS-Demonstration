import time
import random
import networkx as nx
from .models import Router, Packet, MPLSHeader, RouterInterfaceQueue, IMPLICIT_NULL
class Network:
    def __init__(self):
        self.graph=nx.Graph()
        self.routers={}
        self.failed=set()
        self.ldp_messages=0
        self.explicit={}
        self.timeline=[]
        self._te_label=100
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
    def _watch(self,watch):
        if not watch or watch[0] not in self.routers or watch[1] not in self.routers or watch[0]==watch[1]:
            names=sorted(self.routers)
            if len(names)<2:
                return {'src':None,'dst':None,'path':None,'cost':None}
            watch=(names[0],names[-1])
        a,b=watch
        r=self.send(a,self.host_ip(b),'mpls',use_te=False)
        if not r['delivered']:
            return {'src':a,'dst':b,'path':None,'cost':None}
        return {'src':a,'dst':b,'path':r['path'],'cost':r['cost']}
    def _drop_broken_te(self):
        gone=[]
        for key,ex in list(self.explicit.items()):
            path=ex['path']
            ok=all(self.graph.has_edge(u,v) and frozenset((u,v)) not in self.failed for u,v in zip(path,path[1:]))
            if not ok:
                gone.append(list(path))
                del self.explicit[key]
        return gone
    def _record(self,action,a,b,stats,before,after,dropped):
        self.timeline.append({
            'action':action,'a':a,'b':b,
            'ldp_messages':stats['ldp_messages'],'ms':stats['ms'],
            'src':before['src'],'dst':before['dst'],
            'before_path':before['path'],'before_cost':before['cost'],
            'after_path':after['path'],'after_cost':after['cost'],
            'dropped_lsps':dropped,
        })
    def fail_link(self,a,b,watch=None):
        before=self._watch(watch)
        self.failed.add(frozenset((a,b)))
        dropped=self._drop_broken_te()
        stats=self.converge()
        after=self._watch(watch)
        self._record('fail',a,b,stats,before,after,dropped)
        return stats
    def restore_link(self,a,b,watch=None):
        before=self._watch(watch)
        self.failed.discard(frozenset((a,b)))
        stats=self.converge()
        after=self._watch(watch)
        self._record('restore',a,b,stats,before,after,[])
        return stats
    def set_explicit(self,path):
        if not isinstance(path,list) or len(path)<2:
            raise ValueError('An explicit path needs at least two routers, like R1-R5-R6-R4')
        if len(path)!=len(set(path)):
            raise ValueError('The explicit path cannot repeat a router')
        for name in path:
            if name not in self.routers:
                raise ValueError('Unknown router '+str(name))
        for u,v in zip(path,path[1:]):
            if not self.graph.has_edge(u,v):
                raise ValueError('No link between %s and %s'%(u,v))
            if frozenset((u,v)) in self.failed:
                raise ValueError('Link %s to %s is failed'% (u,v))
        k=len(path)-1
        in_lab=[None]*(k+1)
        for i in range(k-1,0,-1):
            in_lab[i]=self._te_label
            self._te_label+=1
        fwd={}
        for i in range(k):
            nh=path[i+1]
            if i==0:
                out=in_lab[1] if k>1 else None
                fwd[path[0]]={'action':'push' if out is not None else 'ip-forward','in':None,'out':out,'nh':nh,'lookup':'IP'}
            else:
                out=in_lab[i+1]
                fwd[path[i]]={'action':'swap' if out is not None else 'pop','in':in_lab[i],'out':out,'nh':nh,'lookup':'LABEL'}
        fwd[path[k]]={'action':'deliver','in':None,'out':None,'nh':None,'lookup':'IP'}
        self.explicit[(path[0],path[k])]={'path':list(path),'fwd':fwd}
        return self.explicit[(path[0],path[k])]
    def clear_explicit(self):
        self.explicit.clear()
    def _shim(self,label,ttl,tc=0,s=1):
        if label is None:
            return None
        hdr = MPLSHeader(label=int(label), tc=int(tc), s=1 if s else 0, ttl=int(ttl))
        return hdr.to_dict()
    def _finish(self,delivered,reason,hops,counts,mode,ttl,at,te,shortest):
        path=[h['router'] for h in hops]
        cost=sum(self.graph[a][b]['cost'] for a,b in zip(path,path[1:])) if len(path)>1 else 0
        out={'delivered':delivered,'reason':reason,'expired':reason.startswith('TTL expired'),'mode':mode,'path':path,'cost':cost,'hops':hops,'ip_lookups':counts['ip'],'label_lookups':counts['label'],'dropped_at':at,'ttl_start':ttl,'te':bool(te)}
        if te and shortest:
            out['shortest_path']=shortest['path']
            out['shortest_cost']=shortest['cost']
        return out
    def _send_explicit(self,src,dst_ip,ttl,ex,mode):
        pkt=Packet(src,dst_ip,ttl)
        hops=[]
        counts={'ip':0,'label':0}
        path=ex['path']
        fwd=ex['fwd']
        i=0
        current=path[0]
        def expire(lookup):
            hops.append({'router':current,'action':'ttl-expired','lookup':lookup,'in_label':None,'out_label':None,'next_hop':None,'ttl':0,'shim':None,'tc':0})
            return self._finish(False,'TTL expired at '+current,hops,counts,mode,ttl,current,True,None)
        while True:
            current=path[i]
            spec=fwd[current]
            if spec['lookup']=='LABEL':
                counts['label']+=1
                if pkt.ttl<=1:
                    return expire('LABEL')
                pkt.ttl-=1
                if spec['action']=='swap':
                    pkt.labels=[spec['out']]
                else:
                    pkt.labels=[]
                hops.append({'router':current,'action':spec['action'],'lookup':'LABEL','in_label':spec['in'],'out_label':spec['out'],'next_hop':spec['nh'],'ttl':pkt.ttl,'shim':self._shim(spec['out'],pkt.ttl),'tc':0})
                i+=1
                continue
            counts['ip']+=1
            if spec['action']=='deliver':
                hops.append({'router':current,'action':'deliver','lookup':'IP','in_label':None,'out_label':None,'next_hop':None,'ttl':pkt.ttl,'shim':None,'tc':0})
                done=self._finish(True,'delivered',hops,counts,mode,ttl,None,True,None)
                return done
            if pkt.ttl<=1:
                return expire('IP')
            pkt.ttl-=1
            if spec['action']=='push':
                pkt.labels=[spec['out']]
            hops.append({'router':current,'action':spec['action'],'lookup':'IP','in_label':None,'out_label':spec['out'],'next_hop':spec['nh'],'ttl':pkt.ttl,'shim':self._shim(spec['out'],pkt.ttl),'tc':0})
            i+=1
    def _owner(self,dst_ip):
        best=None
        best_len=-1
        import ipaddress
        addr=ipaddress.ip_address(dst_ip)
        for r in self.routers.values():
            net=ipaddress.ip_network(r.prefix)
            if addr in net and net.prefixlen>best_len:
                best=r.name
                best_len=net.prefixlen
        return best
    def send(self,src,dst_ip,mode='mpls',ttl=64,use_te=False,traffic_class='BEST_EFFORT',exp=None):
        ex=None
        if mode=='mpls' and use_te:
            owner=self._owner(dst_ip)
            ex=self.explicit.get((src,owner)) if owner else None
        if ex:
            shortest=self.send(src,dst_ip,'mpls',ttl,use_te=False,traffic_class=traffic_class,exp=exp)
            out=self._send_explicit(src,dst_ip,ttl,ex,mode)
            out['shortest_path']=shortest['path']
            out['shortest_cost']=shortest['cost']
            out['te']=True
            return out
        pkt=Packet(src,dst_ip,ttl,traffic_class=traffic_class,exp=exp)
        hops=[]
        counts={'ip':0,'label':0}
        current=src
        pkt_exp=pkt.exp
        def result(delivered,reason,at=None):
            return self._finish(delivered,reason,hops,counts,mode,ttl,at,False,None)
        def expire(lookup):
            hops.append({'router':current,'action':'ttl-expired','lookup':lookup,'in_label':None,'out_label':None,'next_hop':None,'ttl':0,'shim':None,'tc':pkt_exp})
            return result(False,'TTL expired at '+current,current)
        while True:
            r=self.routers[current]
            if pkt.labels:
                counts['label']+=1
                top=pkt.labels[-1]
                in_label=top.label if isinstance(top,MPLSHeader) else top
                entry=r.lfib.get(in_label)
                if entry is None:
                    return result(False,'no label entry at '+current,current)
                if pkt.ttl<=1:
                    return expire('LABEL')
                action,out,nh,fec=entry
                pkt.ttl-=1
                if action=='swap':
                    if isinstance(top,MPLSHeader):
                        top.label=out
                        top.ttl=pkt.ttl
                    else:
                        pkt.labels[-1]=out
                else:
                    pkt.pop_label()
                hops.append({'router':current,'action':action,'lookup':'LABEL','in_label':in_label,'out_label':out,'next_hop':nh,'ttl':pkt.ttl,'shim':self._shim(out,pkt.ttl,tc=pkt_exp),'tc':pkt_exp})
                current=nh
                continue
            counts['ip']+=1
            found=r.lookup_ip(dst_ip)
            if found is None:
                return result(False,'no route at '+current,current)
            fec,(nh,c)=found
            if nh is None:
                hops.append({'router':current,'action':'deliver','lookup':'IP','in_label':None,'out_label':None,'next_hop':None,'ttl':pkt.ttl,'shim':None,'tc':pkt_exp})
                return result(True,'delivered')
            if pkt.ttl<=1:
                return expire('IP')
            pkt.ttl-=1
            action='ip-forward'
            out=None
            if mode=='mpls':
                f=r.ftn.get(fec)
                if f and f[0]=='push':
                    pkt.push_label(label=f[1],tc=pkt_exp,ttl=pkt.ttl)
                    action='push'
                    out=f[1]
            hops.append({'router':current,'action':action,'lookup':'IP','in_label':None,'out_label':out,'next_hop':nh,'ttl':pkt.ttl,'shim':self._shim(out,pkt.ttl,tc=pkt_exp),'tc':pkt_exp})
            current=nh
    def traceroute(self,src,dst_ip,mode='mpls',max_ttl=30,use_te=False):
        probes=[]
        for t in range(1,max_ttl+1):
            r=self.send(src,dst_ip,mode,t,use_te=use_te)
            status='reached' if r['delivered'] else ('expired' if r['expired'] else 'failed')
            probes.append({'ttl':t,'status':status,'router':r['dropped_at'] or r['path'][-1],'path':r['path'],'reason':r['reason']})
            if status!='expired':
                break
        return probes
    def host_ip(self,name):
        return self.routers[name].prefix.split('/')[0].rsplit('.',1)[0]+'.5'
    def load_test(self,n,seed=None):
        rng=random.Random(seed if seed is not None else 1)
        names=list(self.routers)
        if len(names)<2:
            raise ValueError('Need at least two routers')
        acc={'packets':0,'delivered':0,'hops':0,'mpls_ip':0,'mpls_label':0,'ip_only':0}
        for _ in range(n):
            a=rng.choice(names)
            b=rng.choice(names)
            while b==a:
                b=rng.choice(names)
            dst=self.host_ip(b)
            ip=self.send(a,dst,'ip',use_te=False)
            m=self.send(a,dst,'mpls',use_te=False)
            acc['packets']+=1
            if ip['delivered'] and m['delivered']:
                acc['delivered']+=1
                acc['hops']+=len(ip['path'])-1
                acc['mpls_ip']+=m['ip_lookups']
                acc['mpls_label']+=m['label_lookups']
                acc['ip_only']+=ip['ip_lookups']
        d=acc['delivered'] or 1
        saved=round(100*(acc['ip_only']-acc['mpls_ip'])/acc['ip_only'],1) if acc['ip_only'] else 0
        return {
            'packets':acc['packets'],'delivered':acc['delivered'],
            'avg_hops':round(acc['hops']/d,2) if acc['delivered'] else 0,
            'avg_mpls_ip':round(acc['mpls_ip']/d,2) if acc['delivered'] else 0,
            'avg_mpls_label':round(acc['mpls_label']/d,2) if acc['delivered'] else 0,
            'avg_ip_only':round(acc['ip_only']/d,2) if acc['delivered'] else 0,
            'ip_replaced_pct':saved,
        }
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
        return {
            'nodes':[{'id':n,'prefix':self.routers[n].prefix} for n in self.graph.nodes],
            'edges':[{'from':a,'to':b,'cost':d['cost'],'failed':frozenset((a,b)) in self.failed} for a,b,d in self.graph.edges(data=True)],
            'ldp_messages':self.ldp_messages,
            'te':[{'src':k[0],'dst':k[1],'path':ex['path']} for k,ex in self.explicit.items()],
            'timeline':self.timeline,
        }
    def simulate_qos_congestion(self, bottleneck=('R2','R3'), packet_counts=None, buffer_size=8):
        """Simulates interface congestion over a specified link under mixed EXP traffic.
        packet_counts: dict like {'VOICE': 5, 'VIDEO': 5, 'BEST_EFFORT': 10}
        buffer_size: interface queue capacity.
        Returns detailed transmission order, queuing delays, and drop statistics.
        """
        counts = packet_counts or {'VOICE': 4, 'VIDEO': 6, 'BEST_EFFORT': 10}
        q = RouterInterfaceQueue(max_buffer=buffer_size)
        
        # Ingest packets in mixed order
        all_packets = []
        pid = 1
        for tc, n in counts.items():
            for _ in range(n):
                pkt = Packet('R1', '10.0.4.5', traffic_class=tc)
                pkt.id = f"{tc}-{pid}"
                pid += 1
                all_packets.append(pkt)
        
        random.seed(42)
        random.shuffle(all_packets)
        
        enqueued_log = []
        for pkt in all_packets:
            success, reason = q.enqueue(pkt)
            enqueued_log.append({'id': pkt.id, 'tc': pkt.traffic_class, 'exp': pkt.exp, 'success': success, 'reason': reason})
        
        # Service packets with Strict Priority scheduler
        served = []
        order = 1
        while True:
            pkt = q.dequeue()
            if not pkt:
                break
            served.append({
                'order': order,
                'id': getattr(pkt, 'id', 'unknown'),
                'tc': pkt.traffic_class,
                'exp': pkt.exp,
                'priority': 'Strict Priority EF' if pkt.exp==5 else ('AF' if pkt.exp==4 else 'BE')
            })
            order += 1
            
        return {
            'bottleneck': bottleneck,
            'buffer_size': buffer_size,
            'total_offered': len(all_packets),
            'delivered': len(served),
            'dropped': len(q.dropped_packets),
            'dropped_details': [{'id': getattr(d['packet'], 'id', 'pkt'), 'tc': d['packet'].traffic_class, 'exp': d['packet'].exp, 'reason': d['reason']} for d in q.dropped_packets],
            'served_order': served
        }

    def router_info(self,name):
        r=self.routers[name]
        te=[]
        for ex in self.explicit.values():
            spec=ex['fwd'].get(name)
            if spec:
                te.append({'path':' - '.join(ex['path']),'action':spec['action'],'in_label':spec['in'],'out_label':spec['out'],'next_hop':spec['nh']})
        return {'name':name,'prefix':r.prefix,'routing_table':[{'fec':f,'next_hop':e[0],'cost':e[1]} for f,e in sorted(r.routing_table.items())],'lfib':[{'in_label':l,'action':e[0],'out_label':e[1],'next_hop':e[2],'fec':e[3]} for l,e in sorted(r.lfib.items())],'ftn':[{'fec':f,'action':e[0],'label':e[1],'next_hop':e[2]} for f,e in sorted(r.ftn.items())],'local_labels':r.local_labels,'te':te}