from engine.topology import build_sample_network
net=build_sample_network()
for mode in ('ip','mpls'):
    r=net.send('R1','10.0.4.5',mode)
    print(mode,r['path'],'ip lookups',r['ip_lookups'],'label lookups',r['label_lookups'],'cost',r['cost'])
    for h in r['hops']:
        print(' ',h)
print(net.fail_link('R2','R3'))
r=net.send('R1','10.0.4.5','mpls')
print(r['path'],r['cost'])