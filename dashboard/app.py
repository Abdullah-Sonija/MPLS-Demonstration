import os,sys,random
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from flask import Flask,jsonify,request,send_from_directory
from engine.topology import build_sample_network,build_random_network
app=Flask(__name__,static_folder='static')
net=build_sample_network()
def parse_ttl(value):
    try:
        t=int(value if value is not None else 64)
    except (TypeError,ValueError):
        raise ValueError('TTL must be a whole number')
    if t<1 or t>255:
        raise ValueError('TTL must be between 1 and 255')
    return t
def dst_ip_of(name):
    return net.routers[name].prefix.split('/')[0].rsplit('.',1)[0]+'.5'
@app.route('/')
def index():
    return send_from_directory(app.static_folder,'index.html')
@app.route('/api/topology')
def topology():
    return jsonify(net.to_dict())
@app.route('/api/router/<name>')
def router(name):
    if name not in net.routers:
        return jsonify({'error':'unknown router'}),404
    return jsonify(net.router_info(name))
@app.route('/api/generate',methods=['POST'])
def generate():
    global net
    d=request.get_json()
    try:
        n=int(d.get('routers'))
        m=int(d.get('links'))
        seed=d.get('seed')
        seed=int(seed) if seed not in (None,'') else random.randint(1,99999)
    except (TypeError,ValueError):
        return jsonify({'error':'Routers, links and seed must be whole numbers'}),400
    try:
        new=build_random_network(n,m,seed)
    except ValueError as e:
        return jsonify({'error':str(e)}),400
    net=new
    return jsonify({'topology':net.to_dict(),'seed':seed})
@app.route('/api/stats')
def stats():
    return jsonify(net.lookup_stats())
@app.route('/api/send',methods=['POST'])
def send():
    d=request.get_json()
    src=d.get('src')
    dst=d.get('dst')
    if src not in net.routers or dst not in net.routers:
        return jsonify({'error':'unknown router'}),400
    try:
        ttl=parse_ttl(d.get('ttl'))
    except ValueError as e:
        return jsonify({'error':str(e)}),400
    ip=dst_ip_of(dst)
    return jsonify({'dst_ip':ip,'mpls':net.send(src,ip,'mpls',ttl),'ip':net.send(src,ip,'ip',ttl)})
@app.route('/api/traceroute',methods=['POST'])
def traceroute():
    d=request.get_json()
    src=d.get('src')
    dst=d.get('dst')
    mode=d.get('mode','mpls')
    if src not in net.routers or dst not in net.routers or mode not in ('mpls','ip'):
        return jsonify({'error':'unknown router or mode'}),400
    ip=dst_ip_of(dst)
    return jsonify({'dst_ip':ip,'probes':net.traceroute(src,ip,mode)})
@app.route('/api/link',methods=['POST'])
def link():
    d=request.get_json()
    a=d.get('a')
    b=d.get('b')
    if not net.graph.has_edge(a,b):
        return jsonify({'error':'no such link'}),400
    stats=net.fail_link(a,b) if d.get('failed') else net.restore_link(a,b)
    return jsonify({'stats':stats,'topology':net.to_dict()})
@app.route('/api/reset',methods=['POST'])
def reset():
    global net
    net=build_sample_network()
    return jsonify(net.to_dict())
if __name__=='__main__':
    app.run(debug=True)