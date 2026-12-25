"""Writes configs/*.txt (paste-ready CLI)."""
def n(v): return f"192.168.{v}.0 0.0.0.255"
SRV="192.168.30.10"
def out(name,body): open(f"configs/{name}.txt","w").write(f"enable\nconfigure terminal\nhostname {name}\nno ip domain-lookup\n{body}\nend\nwrite memory\n")
SSH="""ip domain-name farm.test
username farmadmin secret Demo-Admin-2026
enable secret Demo-Enable-2026
crypto key generate rsa
2048
ip ssh version 2
ip access-list standard MGMT-ONLY
 permit 192.168.99.0 0.0.0.255
line vty 0 4
 access-class MGMT-ONLY in
 login local
 transport input ssh"""
VL={10:"SENSORS",20:"ACTUATORS",30:"SERVER",40:"FARMER",50:"VISITORS",99:"MGMT",998:"PARKING",999:"NATIVE"}
vl="".join(f"vlan {v}\n name {k}\n" for v,k in VL.items())
TR=" switchport mode trunk\n switchport trunk native vlan 999\n switchport trunk allowed vlan 10,20,30,40,50,99,999"
def access(port,v): return f"interface {port}\n switchport mode access\n switchport access vlan {v}\n switchport port-security\n switchport port-security mac-address sticky\n switchport port-security violation restrict\n spanning-tree portfast\n spanning-tree bpduguard enable\n"
def parked(ports): return "".join(f"interface {p}\n switchport mode access\n switchport access vlan 998\n shutdown\n" for p in ports)
def F(a,b): return [f"FastEthernet0/{i}" for i in range(a,b+1)]
def gig(i,ip,nat=""): return f"interface GigabitEthernet0/{i}\n ip address {ip}\n{nat} no shutdown\n"
out("ISP-RTR",gig(0,"203.0.113.1 255.255.255.252")+gig(1,"198.51.100.1 255.255.255.0").strip())
routes="".join(f"ip route 192.168.{v}.0 255.255.255.0 10.0.0.2\n" for v in (10,20,30,40,50,99))
out("R1",gig(0,"203.0.113.2 255.255.255.252"," ip nat outside\n")+gig(1,"10.0.0.1 255.255.255.252"," ip nat inside\n")+
 "ip route 0.0.0.0 0.0.0.0 203.0.113.1\n"+routes+"ip access-list standard NAT-USERS\n permit 192.168.40.0 0.0.0.255\n permit 192.168.50.0 0.0.0.255\nip nat inside source list NAT-USERS interface GigabitEthernet0/0 overload\n"+SSH)
DH=" permit udp any eq bootpc any eq bootps\n"
def acl(name,rules): return f"ip access-list extended {name}\n"+"".join(f" {r}\n" for r in rules)
def dev_acls(tag,v): return (acl(f"{tag}-IN",[f"permit ip {n(v)} host {SRV}",f"permit icmp {n(v)} {n(99)} echo-reply","deny ip any any"])+
 acl(f"{tag}-OUT",[f"permit ip host {SRV} {n(v)}",f"permit icmp {n(99)} {n(v)} echo","deny ip any any"]))
def web(v): return [f"permit tcp {n(v)} host {SRV} eq www",f"permit tcp {n(v)} host {SRV} eq 443",f"permit udp {n(v)} host {SRV} eq domain"]
def inside(v): return [f"deny ip {n(v)} 192.168.0.0 0.0.255.255",f"deny ip {n(v)} 10.0.0.0 0.255.255.255",f"deny ip {n(v)} 203.0.113.0 0.0.0.3",f"permit ip {n(v)} any"]
acls=(dev_acls("SENSOR",10)+dev_acls("ACTUATOR",20)+
 acl("SERVER-IN",[f"permit ip host {SRV} {n(10)}",f"permit ip host {SRV} {n(20)}",f"permit udp host {SRV} eq bootps any eq bootps"]+
   [f"permit tcp host {SRV} eq {p} {n(v)} established" for v in (40,99) for p in ("www","443")]+
   [f"permit udp host {SRV} eq domain {n(40)}",f"permit udp host {SRV} eq domain {n(50)}","deny ip any any"])+
 acl("FARMER-IN",[DH.strip()]+web(40)+inside(40))+
 acl("VISITOR-IN",[DH.strip(),f"permit udp {n(50)} host {SRV} eq domain"]+inside(50))+
 acl("MGMT-IN",[f"permit tcp {n(99)} {n(99)} eq 22",f"permit tcp {n(99)} host 10.0.0.1 eq 22",f"permit icmp {n(99)} any"]+web(99)+["deny ip any any"]))
apply={10:["SENSOR-IN in","SENSOR-OUT out"],20:["ACTUATOR-IN in","ACTUATOR-OUT out"],30:["SERVER-IN in"],40:["FARMER-IN in"],50:["VISITOR-IN in"],99:["MGMT-IN in"]}
svi="".join(f"interface Vlan{v}\n ip address 192.168.{v}.1 255.255.255.0\n"+(f" ip helper-address {SRV}\n" if v in(40,50) else "")+"".join(f" ip access-group {r}\n" for r in rr)+" no shutdown\n" for v,rr in apply.items())
out("MLS1","ip routing\n"+vl+"interface GigabitEthernet0/1\n no switchport\n ip address 10.0.0.2 255.255.255.252\n no shutdown\n"+
 "".join(f"interface {p}\n switchport trunk encapsulation dot1q\n{TR}\n" for p in F(1,2))+parked(F(3,24)+["GigabitEthernet0/2"])+acls+svi+"ip route 0.0.0.0 0.0.0.0 10.0.0.1\n"+SSH)
def sw(name,ip,ports,used):
    out(name,vl+f"interface GigabitEthernet0/1\n{TR}\n"+"".join(access(f"FastEthernet0/{p}",v) for p,v in ports)+parked([f"FastEthernet0/{i}" for i in range(1,25) if i not in used]+["GigabitEthernet0/2"])+
      f"interface Vlan99\n ip address 192.168.99.{ip} 255.255.255.0\n no shutdown\nip default-gateway 192.168.99.1\n"+SSH)
sw("ASW-OFFICE",11,[(1,30),(2,40),(3,50),(4,99)],[1,2,3,4])
sw("ASW-FIELD",12,[(1,10),(2,10),(3,10),(4,20),(5,20),(6,20)],[1,2,3,4,5,6])
