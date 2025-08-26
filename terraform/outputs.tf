output "resource_group_name" {
  value       = azurerm_resource_group.ad_lab.name
  description = "Name of the resource group"
}

output "virtual_network_name" {
  value       = azurerm_virtual_network.ad_lab.name
  description = "Name of the virtual network"
}

output "jumpbox_public_ip" {
  value       = azurerm_public_ip.jumpbox.ip_address
  description = "Public IP address of the jumpbox"
}

output "domain_name" {
  value       = var.domain_name
  description = "Active Directory domain name"
}

output "domain_netbios_name" {
  value       = var.domain_netbios_name
  description = "Domain NetBIOS name"
}

output "admin_username" {
  value       = var.admin_username
  description = "Administrator username"
}

output "domain_controller_names" {
  value       = azurerm_windows_virtual_machine.dc[*].name
  description = "Names of domain controller VMs"
}

output "domain_controller_private_ips" {
  value       = azurerm_network_interface.dc[*].private_ip_address
  description = "Private IP addresses of domain controllers"
}

output "workstation_names" {
  value       = azurerm_windows_virtual_machine.workstation[*].name
  description = "Names of workstation VMs"
}

output "workstation_private_ips" {
  value       = azurerm_network_interface.workstation[*].private_ip_address
  description = "Private IP addresses of workstations"
}

output "server_names" {
  value       = var.server_count > 0 ? azurerm_windows_virtual_machine.server[*].name : []
  description = "Names of additional server VMs"
}

output "server_private_ips" {
  value       = var.server_count > 0 ? azurerm_network_interface.server[*].private_ip_address : []
  description = "Private IP addresses of additional servers"
}

output "server_roles" {
  value       = var.server_roles
  description = "Enabled server roles"
}

output "deployment_summary" {
  value = {
    domain_controllers = var.domain_controller_count
    workstations       = var.workstation_count
    servers            = var.server_count
    total_vms          = var.domain_controller_count + var.workstation_count + var.server_count
    server_roles       = var.server_roles
  }
  description = "Summary of deployed resources"
}

output "connection_instructions" {
  value = templatefile("${path.module}/connection-instructions.tpl", {
    jumpbox_ip          = azurerm_public_ip.jumpbox.ip_address
    admin_username      = var.admin_username
    domain_name         = var.domain_name
    domain_netbios_name = var.domain_netbios_name

    domain_controllers = [
      for i in range(var.domain_controller_count) : {
        name = azurerm_windows_virtual_machine.dc[i].name
        ip   = azurerm_network_interface.dc[i].private_ip_address
        port = 3389 + i
      }
    ]

    workstations = [
      for i in range(var.workstation_count) : {
        name = azurerm_windows_virtual_machine.workstation[i].name
        ip   = azurerm_network_interface.workstation[i].private_ip_address
        port = 4389 + i
      }
    ]

    servers = var.server_count > 0 ? [
      for i in range(var.server_count) : {
        name  = azurerm_windows_virtual_machine.server[i].name
        ip    = azurerm_network_interface.server[i].private_ip_address
        port  = 5389 + i
        roles = var.server_roles
      }
    ] : []
  })
  description = "Instructions for connecting to the lab environment"
}
