import matplotlib.pyplot as plt
from engine.network import Network
def line(n):
    net=Network()
    for i in range(1,n+1):
        net.add_router('R%d'%i,'10.0.%d.0/24'%i)
    for i in range(1,n):
        net.add_link('R%d'%i,'R%d'%(i+1),1)
    net.converge()
    return net
sizes=list(range(3,13))
ip_only=[]
mpls_ip=[]
mpls_label=[]
for n in sizes:
    net=line(n)
    dst='10.0.%d.5'%n
    a=net.send('R1',dst,'ip')
    b=net.send('R1',dst,'mpls')
    ip_only.append(a['ip_lookups'])
    mpls_ip.append(b['ip_lookups'])
    mpls_label.append(b['label_lookups'])
plt.plot(sizes,ip_only,marker='o',label='IP forwarding: IP lookups')
plt.plot(sizes,mpls_ip,marker='s',label='MPLS: IP lookups')
plt.plot(sizes,mpls_label,marker='^',label='MPLS: label lookups')
plt.xlabel('Number of routers on the path')
plt.ylabel('Number of lookups')
plt.legend()
plt.grid(True)
plt.savefig('lookups.png',dpi=150)