terraform {
  required_version = ">= 1.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.0"
    }
  }
}

provider "azurerm" {
  features {
    virtual_machine {
      # Speed up VM deletion
      delete_os_disk_on_deletion     = true
      graceful_shutdown              = false
      skip_shutdown_and_force_delete = true
    }

    resource_group {
      # Prevent accidental deletion but speed up when needed
      prevent_deletion_if_contains_resources = false
    }
  }

  # Skip provider registration to speed up init
  skip_provider_registration = true
  environment                = "public"
}

provider "random" {}

resource "azurerm_resource_group" "ad_lab" {
  name     = var.resource_group_name
  location = var.location
  timeouts {
    create = "10m"
    read   = "5m"
    update = "10m"
    delete = "10m"
  }
  tags = {
    Environment = var.environment_tag
    Project     = var.project_tag
  }
}

resource "azurerm_virtual_network" "ad_lab" {
  name                = var.vnet_name
  resource_group_name = azurerm_resource_group.ad_lab.name
  location            = azurerm_resource_group.ad_lab.location
  address_space       = [var.vnet_address_space]
  dns_servers         = [var.primary_dns_server, var.secondary_dns_server]
  timeouts {
    create = "10m"
    read   = "5m"
    update = "10m"
    delete = "10m"
  }
  tags = {
    Environment = var.environment_tag
    Project     = var.project_tag
  }
}

resource "azurerm_subnet" "domain_controllers" {
  name                 = var.dc_subnet_name
  resource_group_name  = azurerm_resource_group.ad_lab.name
  virtual_network_name = azurerm_virtual_network.ad_lab.name
  address_prefixes     = [var.dc_subnet_prefix]

  timeouts {
    create = "10m"
    read   = "5m"
    update = "10m"
    delete = "10m"
  }
  depends_on = [azurerm_virtual_network.ad_lab]
}

resource "azurerm_subnet" "workstations" {
  name                 = var.workstation_subnet_name
  resource_group_name  = azurerm_resource_group.ad_lab.name
  virtual_network_name = azurerm_virtual_network.ad_lab.name
  address_prefixes     = [var.workstation_subnet_prefix]

  timeouts {
    create = "10m"
    read   = "5m"
    update = "10m"
    delete = "10m"
  }
  depends_on = [azurerm_virtual_network.ad_lab]
}

resource "azurerm_subnet" "jumpbox" {
  name                 = var.jumpbox_subnet_name
  resource_group_name  = azurerm_resource_group.ad_lab.name
  virtual_network_name = azurerm_virtual_network.ad_lab.name
  address_prefixes     = [var.jumpbox_subnet_prefix]

  timeouts {
    create = "10m"
    read   = "5m"
    update = "10m"
    delete = "10m"
  }
  depends_on = [azurerm_virtual_network.ad_lab]
}

resource "azurerm_subnet" "servers" {
  name                 = "servers-subnet"
  resource_group_name  = azurerm_resource_group.ad_lab.name
  virtual_network_name = azurerm_virtual_network.ad_lab.name
  address_prefixes     = [var.server_subnet_prefix]

  timeouts {
    create = "10m"
    read   = "5m"
    update = "10m"
    delete = "10m"
  }
  depends_on = [azurerm_virtual_network.ad_lab]
}

resource "azurerm_network_security_group" "domain_controllers" {
  name                = var.dc_nsg_name
  location            = azurerm_resource_group.ad_lab.location
  resource_group_name = azurerm_resource_group.ad_lab.name

  timeouts {
    create = "10m"
    read   = "5m"
    update = "10m"
    delete = "10m"
  }
  security_rule {
    name                       = "AllowRDP"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = tostring(var.rdp_port)
    source_address_prefix      = "VirtualNetwork"
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "AllowADTraffic"
    priority                   = 110
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_ranges    = [tostring(var.ad_ldap_port), tostring(var.ad_ldaps_port), tostring(var.ad_global_catalog_port), tostring(var.ad_global_catalog_ssl_port), "49152-65535"]
    source_address_prefix      = var.vnet_address_space
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "AllowWinRM"
    priority                   = 120
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = tostring(var.winrm_port)
    source_address_prefix      = "VirtualNetwork"
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "AllowICMP"
    priority                   = 130
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Icmp"
    source_port_range          = "*"
    destination_port_range     = "*"
    source_address_prefix      = var.vnet_address_space
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "AllowInternetOutbound"
    priority                   = 100
    direction                  = "Outbound"
    access                     = "Allow"
    protocol                   = "*"
    source_port_range          = "*"
    destination_port_range     = "*"
    source_address_prefix      = "*"
    destination_address_prefix = "Internet"
  }

  security_rule {
    name                       = "AllowVirtualNetworkOutbound"
    priority                   = 110
    direction                  = "Outbound"
    access                     = "Allow"
    protocol                   = "*"
    source_port_range          = "*"
    destination_port_range     = "*"
    source_address_prefix      = "*"
    destination_address_prefix = "VirtualNetwork"
  }

  tags = {
    Environment = var.environment_tag
    Project     = var.project_tag
  }
}

resource "azurerm_network_security_group" "workstations" {
  name                = var.workstation_nsg_name
  location            = azurerm_resource_group.ad_lab.location
  resource_group_name = azurerm_resource_group.ad_lab.name

  timeouts {
    create = "10m"
    read   = "5m"
    update = "10m"
    delete = "10m"
  }
  security_rule {
    name                       = "AllowRDP"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = tostring(var.rdp_port)
    source_address_prefix      = "VirtualNetwork"
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "AllowWinRM"
    priority                   = 110
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = tostring(var.winrm_port)
    source_address_prefix      = "VirtualNetwork"
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "AllowICMP"
    priority                   = 130
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Icmp"
    source_port_range          = "*"
    destination_port_range     = "*"
    source_address_prefix      = var.vnet_address_space
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "AllowInternetOutbound"
    priority                   = 100
    direction                  = "Outbound"
    access                     = "Allow"
    protocol                   = "*"
    source_port_range          = "*"
    destination_port_range     = "*"
    source_address_prefix      = "*"
    destination_address_prefix = "Internet"
  }

  security_rule {
    name                       = "AllowVirtualNetworkOutbound"
    priority                   = 110
    direction                  = "Outbound"
    access                     = "Allow"
    protocol                   = "*"
    source_port_range          = "*"
    destination_port_range     = "*"
    source_address_prefix      = "*"
    destination_address_prefix = "VirtualNetwork"
  }

  tags = {
    Environment = var.environment_tag
    Project     = var.project_tag
  }
}

resource "azurerm_network_security_group" "jumpbox" {
  name                = var.jumpbox_nsg_name
  location            = azurerm_resource_group.ad_lab.location
  resource_group_name = azurerm_resource_group.ad_lab.name

  timeouts {
    create = "10m"
    read   = "5m"
    update = "10m"
    delete = "10m"
  }
  security_rule {
    name                       = "AllowSSH"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = tostring(var.ssh_port)
    source_address_prefix      = var.source_ssh_ip
    destination_address_prefix = "*"
  }

  tags = {
    Environment = var.environment_tag
    Project     = var.project_tag
  }
}

resource "azurerm_subnet_network_security_group_association" "domain_controllers" {
  subnet_id                 = azurerm_subnet.domain_controllers.id
  network_security_group_id = azurerm_network_security_group.domain_controllers.id
}

resource "azurerm_subnet_network_security_group_association" "workstations" {
  subnet_id                 = azurerm_subnet.workstations.id
  network_security_group_id = azurerm_network_security_group.workstations.id
}

resource "azurerm_subnet_network_security_group_association" "jumpbox" {
  subnet_id                 = azurerm_subnet.jumpbox.id
  network_security_group_id = azurerm_network_security_group.jumpbox.id
}
