"""Builds labs/smart-rice-farm.pkt. Needs: pip install packet-tracer-pkt-format ; openssl."""
import re,copy,subprocess
import xml.etree.ElementTree as ET
from pkt_core.builder import Lab
exec(open("configs.py").read())
def md5(p): return subprocess.check_output(["openssl","passwd","-1","-salt","mERr",p],text=True).strip()
lab=Lab(); lab.prune_seed_devices(); ids={}
def sub(e,t):
    x=e.find(t)
    return x if x is not None else ET.SubElement(e,t)
def setv(e,**kw):
    for k,v in kw.items(): sub(e,k).text=v
def add(model,name,x,y):
    ids[name]=lab.add_device(model,name,x,y); return lab._els[ids[name]].find("ENGINE")
def ios(model,name,x,y):
    e=add(model,name,x,y); cfg=["!"]; ifs={}; cur=None
    for l in open(f"configs/{name}.txt").read().splitlines():
        s=l.strip()
        if s in("enable","configure terminal","end","write memory","no shutdown","2048") or s.startswith("crypto key"): continue
        if l.startswith(("vlan "," name ")): continue
        for k in("username farmadmin secret ","enable secret "):
            if s.startswith(k): l=k+"5 "+md5(s[len(k):])
        if l.startswith("interface "): cur=l.split()[1]; ifs[cur]=[]
        elif l.startswith(" ") and cur: ifs[cur].append(s)
        else: cur=None
        cfg.append(l)
    cfg.append("end")
    for tag in("RUNNINGCONFIG","STARTUPCONFIG"):
        r=sub(e,tag); r.clear()
        for l in cfg: ET.SubElement(r,"LINE").text=l
    setv(e,SYS_NAME=name)
    if model=="2911": names=[f"GigabitEthernet0/{i}" for i in range(3)]
    else:
        names=[f"FastEthernet0/{i}" for i in range(1,25)]+["GigabitEthernet0/1","GigabitEthernet0/2"]
        v=sub(e,"VLANS")
        for num,nm in VL.items(): ET.SubElement(v,"VLAN",number=str(num),rspan="0",name=nm)
    for nm,p in zip(names,e.iter("PORT")):
        lines=ifs.get(nm,[])
        if "shutdown" in lines: setv(p,POWER="false")
        elif model=="2911" and lines: setv(p,POWER="true")
        for l in lines:
            m=re.match(r"ip address (\S+) (\S+)",l)
            if m: setv(p,IP=m[1],SUBNET=m[2])
def host(model,name,x,y,ip=None,gw="",dns=""):
    e=add(model,name,x,y); p=next(e.iter("PORT"))
    setv(p,POWER="true",IP=ip or "",SUBNET="255.255.255.0" if ip else "",PORT_GATEWAY=gw,PORT_DNS=dns,PORT_DHCP_ENABLE="false" if ip else "true")
    setv(e,GATEWAY=gw,SYS_NAME=name); return e
def server(name,x,y,ip,gw,page=None,farm=False):
    e=host("Server-PT",name,x,y,ip,gw,ip if farm else "")
    if page:
        for f in e.iter("FILE"):
            if f.findtext("NAME")=="index.html":
                c=sub(f,"FILE_CONTENT"); c.clear(); c.set("class","CTextFileContent"); ET.SubElement(c,"TEXT").text=page
    d=e.find(".//DNS_SERVER"); setv(d,ENABLED="1" if farm else "0"); db=sub(d,"NAMESERVER-DATABASE"); db.clear()
    if farm:
        for nm,a in(("farm.test",ip),("www.example.test","198.51.100.10")):
            r=ET.SubElement(db,"RESOURCE-RECORD"); setv(r,TYPE="A-REC",NAME=nm,TTL="86400",IPADDRESS=a)
    ap=e.find(".//DHCP_SERVERS/ASSOCIATED_PORTS")
    for x_ in ap.findall("ASSOCIATED_PORT")[1:]: ap.remove(x_)
    ds=ap.find("ASSOCIATED_PORT/DHCP_SERVER"); setv(ds,ENABLED="1" if farm else "0")
    pools=ds.find("POOLS"); base=copy.deepcopy(pools.find("POOL")); pools.clear()
    def pool(nm,v,gwy,start,end,dns):
        q=copy.deepcopy(base); setv(q,NAME=nm,NETWORK=f"{v}.0",MASK="255.255.255.0",DEFAULT_ROUTER=gwy,START_IP=f"{v}.{start}",END_IP=f"{v}.{end}",DNS_SERVER=dns,MAX_USERS="100"); pools.append(q)
    pool("serverPool",ip.rsplit(".",1)[0],"0.0.0.0",0,255,"0.0.0.0")
    if farm:
        pool("FARMER","192.168.40","192.168.40.1",100,199,ip); pool("VISITORS","192.168.50","192.168.50.1",100,199,ip)
ios("2911","ISP-RTR",250,60); ios("2911","R1",480,60)
server("WEB-SRV",80,60,"198.51.100.10","198.51.100.1",page="<h1>Simulated internet</h1><p>If you can read this, internet access works.</p>")
ios("3560-24PS","MLS1",480,200); ios("2960-24TT","ASW-OFFICE",250,340); ios("2960-24TT","ASW-FIELD",760,340)
server("FARM-SRV",90,500,"192.168.30.10","192.168.30.1",farm=True)
host("PC-PT","FARMER-PC",200,500); host("PC-PT","VISITOR-PC",310,500); host("PC-PT","ADMIN-PC",420,500,"192.168.99.50","192.168.99.1","192.168.30.10")
FIELD=[("Water Level Monitor","WATER-LEVEL",10,11),("Humiture Monitor","SOIL-MOISTURE",10,12),("Temperature Monitor","TEMPERATURE",10,13),
       ("Lawn Sprinkler","PUMP",20,11),("Water Drain","DRAIN-GATE",20,12),("Siren","SIREN",20,13)]
for i,(m,nm,v,h) in enumerate(FIELD): host(m,nm,560+i*95,500,f"192.168.{v}.{h}",f"192.168.{v}.1")
G="GigabitEthernet0/";F_="FastEthernet0/"
links=[("WEB-SRV","FastEthernet0","ISP-RTR",G+"1",True),("ISP-RTR",G+"0","R1",G+"0",True),("R1",G+"1","MLS1",G+"1",False),
 ("MLS1",F_+"1","ASW-OFFICE",G+"1",True),("MLS1",F_+"2","ASW-FIELD",G+"1",True)]
links+=[("ASW-OFFICE",F_+str(i),d,"FastEthernet0",False) for i,d in enumerate(["FARM-SRV","FARMER-PC","VISITOR-PC","ADMIN-PC"],1)]
links+=[("ASW-FIELD",F_+str(i),f[1],"FastEthernet0",False) for i,f in enumerate(FIELD,1)]
for a,ap,b,bp,cross in links:
    lab.link(ids[a],ap,ids[b],bp)
    if cross: lab.net.find("LINKS")[-1].find("CABLE/TYPE").text="eCrossOver"
lab.save("labs/smart-rice-farm.pkt")
