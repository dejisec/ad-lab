variable "admin_username" {
  description = "Administrator username for Windows VMs"
  type        = string
  default     = "ad-lab-admin"
}

variable "admin_password" {
  description = "Administrator password for Windows VMs"
  type        = string
  sensitive   = true
}

variable "domain_name" {
  description = "Active Directory domain name"
  type        = string
  default     = "mancity.local"
}

variable "domain_netbios_name" {
  description = "Active Directory domain NetBIOS name"
  type        = string
  default     = "MANCITY"
}

variable "location" {
  description = "Azure region for resources"
  type        = string
  default     = "East US"
}

variable "resource_group_name" {
  description = "Name of the resource group"
  type        = string
  default     = "ad-lab-rg"
}

variable "vnet_name" {
  description = "Name of the virtual network"
  type        = string
  default     = "ad-lab-vnet"
}

variable "vnet_address_space" {
  description = "Address space for the virtual network"
  type        = string
  default     = "10.0.0.0/16"
}

variable "dc_subnet_name" {
  description = "Name of the domain controllers subnet"
  type        = string
  default     = "domain-controllers-subnet"
}

variable "dc_subnet_prefix" {
  description = "Address prefix for domain controllers subnet"
  type        = string
  default     = "10.0.1.0/24"
}

variable "workstation_subnet_name" {
  description = "Name of the workstations subnet"
  type        = string
  default     = "workstations-subnet"
}

variable "workstation_subnet_prefix" {
  description = "Address prefix for workstations subnet"
  type        = string
  default     = "10.0.2.0/24"
}

variable "jumpbox_subnet_name" {
  description = "Name of the jumpbox subnet"
  type        = string
  default     = "jumpbox-subnet"
}

variable "jumpbox_subnet_prefix" {
  description = "Address prefix for jumpbox subnet"
  type        = string
  default     = "10.0.3.0/24"
}

variable "server_subnet_prefix" {
  description = "Address prefix for servers subnet"
  type        = string
  default     = "10.0.4.0/24"
}

variable "dc_private_ip" {
  description = "Private IP address for domain controller"
  type        = string
  default     = "10.0.1.10"
}

variable "workstation_private_ip" {
  description = "Private IP address for workstation"
  type        = string
  default     = "10.0.2.10"
}

variable "jumpbox_private_ip" {
  description = "Private IP address for jumpbox"
  type        = string
  default     = "10.0.3.20"
}

variable "source_ssh_ip" {
  description = "Source SSH IP address"
  type        = string
  default     = "203.22.1.34"
}

variable "primary_dns_server" {
  description = "Primary DNS server IP address"
  type        = string
  default     = "168.63.129.16"
}

variable "secondary_dns_server" {
  description = "Secondary DNS server IP address"
  type        = string
  default     = "8.8.8.8"
}

variable "dc_nsg_name" {
  description = "Name of the domain controllers NSG"
  type        = string
  default     = "domain-controllers-nsg"
}

variable "workstation_nsg_name" {
  description = "Name of the workstations NSG"
  type        = string
  default     = "workstations-nsg"
}

variable "jumpbox_nsg_name" {
  description = "Name of the jumpbox NSG"
  type        = string
  default     = "jumpbox-nsg"
}

variable "server_nsg_name" {
  description = "Name of the servers NSG"
  type        = string
  default     = "servers-nsg"
}

variable "dc_name_prefix" {
  description = "Prefix for domain controller VM names"
  type        = string
  default     = "Etihad-DC"
}

variable "dc_nic_prefix" {
  description = "Prefix for domain controller NIC names"
  type        = string
  default     = "etihad-dc"
}

variable "workstation_name_prefix" {
  description = "Prefix for workstation VM names"
  type        = string
  default     = "Doku-PC"
}

variable "workstation_nic_prefix" {
  description = "Prefix for workstation NIC names"
  type        = string
  default     = "doku-pc"
}

variable "server_name_prefix" {
  description = "Prefix for server VM names"
  type        = string
  default     = "Server"
}

variable "server_nic_prefix" {
  description = "Prefix for server NIC names"
  type        = string
  default     = "server"
}

variable "dc_vm_size" {
  description = "VM size for domain controllers"
  type        = string
  default     = "Standard_B2s"
}

variable "workstation_vm_size" {
  description = "VM size for workstations"
  type        = string
  default     = "Standard_B2s"
}

variable "server_vm_size" {
  description = "VM size for servers"
  type        = string
  default     = "Standard_B2s"
}

variable "jumpbox_vm_size" {
  description = "VM size for jumpbox"
  type        = string
  default     = "Standard_B1s"
}

variable "storage_account_type" {
  description = "Storage account type for VM disks"
  type        = string
  default     = "Premium_LRS"
}

variable "jumpbox_storage_account_type" {
  description = "Storage account type for jumpbox VM disk"
  type        = string
  default     = "Standard_LRS"
}

variable "use_spot_instances" {
  description = "Use spot instances for cost savings"
  type        = bool
  default     = true
}

variable "spot_max_bid_price" {
  description = "Maximum bid price for spot instances (-1 means pay up to on-demand price)"
  type        = number
  default     = -1
}

variable "dc_vm_size_priority" {
  description = "Priority list of VM sizes for domain controllers (first available will be used)"
  type        = list(string)
  default     = ["Standard_B2s", "Standard_B2ms", "Standard_D2s_v3", "Standard_DS2_v2", "Standard_A2_v2"]
}

variable "workstation_vm_size_priority" {
  description = "Priority list of VM sizes for workstations (first available will be used)"
  type        = list(string)
  default     = ["Standard_B2s", "Standard_B2ms", "Standard_D2s_v3", "Standard_DS2_v2", "Standard_A2_v2"]
}

variable "server_vm_size_priority" {
  description = "Priority list of VM sizes for servers (first available will be used)"
  type        = list(string)
  default     = ["Standard_B2s", "Standard_B2ms", "Standard_D2s_v3", "Standard_DS2_v2", "Standard_A2_v2"]
}

variable "fallback_locations" {
  description = "List of Azure regions to try if primary location has capacity issues"
  type        = list(string)
  default     = ["East US", "West US 2", "Central US", "West Europe", "North Europe", "Southeast Asia"]
}

variable "dc_image_publisher" {
  description = "Publisher for domain controller VM image"
  type        = string
  default     = "MicrosoftWindowsServer"
}

variable "dc_image_offer" {
  description = "Offer for domain controller VM image"
  type        = string
  default     = "WindowsServer"
}

variable "dc_image_sku" {
  description = "SKU for domain controller VM image"
  type        = string
  default     = "2019-Datacenter"
}

variable "dc_image_version" {
  description = "Version for domain controller VM image"
  type        = string
  default     = "latest"
}

variable "workstation_image_publisher" {
  description = "Publisher for workstation VM image"
  type        = string
  default     = "MicrosoftWindowsDesktop"
}

variable "workstation_image_offer" {
  description = "Offer for workstation VM image"
  type        = string
  default     = "windows-11"
}

variable "workstation_image_sku" {
  description = "SKU for workstation VM image"
  type        = string
  default     = "win11-24h2-pro"
}

variable "workstation_image_version" {
  description = "Version for workstation VM image"
  type        = string
  default     = "latest"
}

variable "server_image_publisher" {
  description = "Publisher for server VM image"
  type        = string
  default     = "MicrosoftWindowsServer"
}

variable "server_image_offer" {
  description = "Offer for server VM image"
  type        = string
  default     = "WindowsServer"
}

variable "server_image_sku" {
  description = "SKU for server VM image"
  type        = string
  default     = "2019-Datacenter"
}

variable "server_image_version" {
  description = "Version for server VM image"
  type        = string
  default     = "latest"
}

variable "jumpbox_image_publisher" {
  description = "Publisher for jumpbox VM image"
  type        = string
  default     = "Canonical"
}

variable "jumpbox_image_offer" {
  description = "Offer for jumpbox VM image"
  type        = string
  default     = "0001-com-ubuntu-server-focal"
}

variable "jumpbox_image_sku" {
  description = "SKU for jumpbox VM image"
  type        = string
  default     = "20_04-lts"
}

variable "jumpbox_image_version" {
  description = "Version for jumpbox VM image"
  type        = string
  default     = "latest"
}

variable "custom_dc_image_id" {
  description = "Custom image ID for domain controllers (optional)"
  type        = string
  default     = null
}

variable "custom_workstation_image_id" {
  description = "Custom image ID for workstations (optional)"
  type        = string
  default     = null
}

variable "custom_server_image_id" {
  description = "Custom image ID for servers (optional)"
  type        = string
  default     = null
}

variable "jumpbox_admin_username" {
  description = "Administrator username for jumpbox VM"
  type        = string
  default     = "azureuser"
}

variable "ssh_public_key_path" {
  description = "Path to SSH public key file"
  type        = string
  default     = "~/.ssh/id_rsa.pub"
}

variable "domain_controller_count" {
  description = "Number of domain controllers to deploy (1-3)"
  type        = number
  default     = 1
  validation {
    condition     = var.domain_controller_count >= 1 && var.domain_controller_count <= 3
    error_message = "Domain controller count must be between 1 and 3."
  }
}

variable "workstation_count" {
  description = "Number of workstations to deploy (1-10)"
  type        = number
  default     = 2
  validation {
    condition     = var.workstation_count >= 1 && var.workstation_count <= 10
    error_message = "Workstation count must be between 1 and 10."
  }
}

variable "server_count" {
  description = "Number of additional servers to deploy (0-5)"
  type        = number
  default     = 0
  validation {
    condition     = var.server_count >= 0 && var.server_count <= 5
    error_message = "Server count must be between 0 and 5."
  }
}

variable "server_roles" {
  description = "List of server roles to enable"
  type        = list(string)
  default     = []
}

variable "environment_tag" {
  description = "Environment tag for resources"
  type        = string
  default     = "Lab"
}

variable "project_tag" {
  description = "Project tag for resources"
  type        = string
  default     = "AD-Lab"
}

variable "rdp_port" {
  description = "RDP port number"
  type        = number
  default     = 3389
}

variable "winrm_port" {
  description = "WinRM port number"
  type        = number
  default     = 5985
}

variable "winrm_protocol" {
  description = "WinRM protocol (Http or Https)"
  type        = string
  default     = "Http"
}

variable "winrm_auth_basic" {
  description = "Enable WinRM Basic authentication (true/false)"
  type        = string
  default     = "true"
}

variable "winrm_allow_unencrypted" {
  description = "Allow WinRM unencrypted connections (true/false)"
  type        = string
  default     = "true"
}

variable "use_dynamic_ips" {
  description = "Use dynamic IP allocation for VMs (true for dynamic, false for static)"
  type        = bool
  default     = false
}

variable "ssh_port" {
  description = "SSH port number"
  type        = number
  default     = 22
}

variable "ad_ldap_port" {
  description = "AD LDAP port number"
  type        = number
  default     = 389
}

variable "ad_ldaps_port" {
  description = "AD LDAPS port number"
  type        = number
  default     = 636
}

variable "ad_global_catalog_port" {
  description = "AD Global Catalog port number"
  type        = number
  default     = 3268
}

variable "ad_global_catalog_ssl_port" {
  description = "AD Global Catalog SSL port number"
  type        = number
  default     = 3269
}
