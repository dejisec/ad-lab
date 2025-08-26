=== AD Lab Connection Instructions ===

Jumpbox Access (Primary Management):
   SSH: ssh azureuser@${jumpbox_ip}
   Switch to ansible user: sudo su - ansible

Domain Controllers:
%{ for dc in domain_controllers ~}
   ${dc.name}: ssh -L ${dc.port}:${dc.ip}:3389 azureuser@${jumpbox_ip}
   Then RDP to: localhost:${dc.port}
%{ endfor ~}

Workstations:
%{ for ws in workstations ~}
   ${ws.name}: ssh -L ${ws.port}:${ws.ip}:3389 azureuser@${jumpbox_ip}
   Then RDP to: localhost:${ws.port}
%{ endfor ~}

%{ if length(servers) > 0 ~}
Additional Servers:
%{ for srv in servers ~}
   ${srv.name}: ssh -L ${srv.port}:${srv.ip}:3389 azureuser@${jumpbox_ip}
   Then RDP to: localhost:${srv.port}
   Roles: ${join(", ", srv.roles)}
%{ endfor ~}
%{ endif ~}

Domain Information:
   Domain Name: ${domain_name}
   NetBIOS Name: ${domain_netbios_name}
   Admin Username: ${admin_username}

Default Users Created:
   - Phil Foden (phil.foden@${domain_name})
   - Jeremy Doku (jeremy.doku@${domain_name})

Security Notes:
   - All Windows VMs are private with no direct internet access
   - Access only through jumpbox SSH tunnels
   - No direct SSH access to Windows VMs
   - RDP ports are mapped to avoid conflicts

Usage Tips:
   - Use RDP client with localhost and the specific port
   - Domain join status: All servers and workstations joined to domain
