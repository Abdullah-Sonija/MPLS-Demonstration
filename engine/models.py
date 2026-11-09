import ipaddress
IMPLICIT_NULL=3
FIRST_LABEL=16
class Packet:
    def __init__(self,src,dst_ip,ttl=64):
        self.src=src
        self.dst_ip=dst_ip
        self.ttl=ttl
        self.labels=[]
class Router:
    def __init__(self,name,prefix):
        self.name=name
        self.prefix=prefix
        self.routing_table={}
        self.nets={}
        self.reset_labels()
    def reset_labels(self):
        self.local_labels={}
        self.bindings={}
        self.lfib={}
        self.ftn={}
        self.next_label=FIRST_LABEL
    def allocate_label(self,fec,is_egress):
        if is_egress:
            self.local_labels[fec]=IMPLICIT_NULL
        else:
            self.local_labels[fec]=self.next_label
            self.next_label+=1
        return self.local_labels[fec]
    def lookup_ip(self,dst_ip):
        addr=ipaddress.ip_address(dst_ip)
        best=None
        best_len=-1
        for fec,entry in self.routing_table.items():
            net=self.nets.get(fec)
            if net is None:
                net=ipaddress.ip_network(fec)
                self.nets[fec]=net
            if addr in net and net.prefixlen>best_len:
                best=(fec,entry)
                best_len=net.prefixlen
        return best