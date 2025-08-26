resource "azurerm_network_interface" "dc" {
  count               = var.domain_controller_count
  name                = "${var.dc_nic_prefix}${format("%02d", count.index + 1)}-nic"
  location            = azurerm_resource_group.ad_lab.location
  resource_group_name = azurerm_resource_group.ad_lab.name

  ip_configuration {
    name                          = "internal"
    subnet_id                     = azurerm_subnet.domain_controllers.id
    private_ip_address_allocation = var.use_dynamic_ips ? "Dynamic" : "Static"
    private_ip_address            = var.use_dynamic_ips ? null : cidrhost(azurerm_subnet.domain_controllers.address_prefixes[0], count.index + 10)
  }

  tags = {
    Environment = var.environment_tag
    Project     = var.project_tag
    Role        = "DomainController"
  }
}

resource "azurerm_windows_virtual_machine" "dc" {
  count               = var.domain_controller_count
  name                = "${var.dc_name_prefix}${format("%02d", count.index + 1)}"
  resource_group_name = azurerm_resource_group.ad_lab.name
  location            = azurerm_resource_group.ad_lab.location
  size                = local.final_dc_vm_size
  admin_username      = var.admin_username
  admin_password      = var.admin_password
  priority            = var.use_spot_instances ? "Spot" : "Regular"
  eviction_policy     = var.use_spot_instances ? "Deallocate" : null
  max_bid_price       = var.use_spot_instances ? var.spot_max_bid_price : null
  network_interface_ids = [
    azurerm_network_interface.dc[count.index].id,
  ]

  os_disk {
    caching              = "ReadWrite"
    storage_account_type = var.storage_account_type
  }

  dynamic "source_image_reference" {
    for_each = var.custom_dc_image_id == null ? [1] : []
    content {
      publisher = var.dc_image_publisher
      offer     = var.dc_image_offer
      sku       = var.dc_image_sku
      version   = var.dc_image_version
    }
  }

  source_image_id = var.custom_dc_image_id

  winrm_listener {
    protocol = var.winrm_protocol
  }

  tags = {
    Environment = var.environment_tag
    Project     = var.project_tag
    Role        = "DomainController"
    Index       = count.index
  }
}

resource "azurerm_network_interface" "workstation" {
  count               = var.workstation_count
  name                = "${var.workstation_nic_prefix}${format("%02d", count.index + 1)}-nic"
  location            = azurerm_resource_group.ad_lab.location
  resource_group_name = azurerm_resource_group.ad_lab.name

  ip_configuration {
    name                          = "internal"
    subnet_id                     = azurerm_subnet.workstations.id
    private_ip_address_allocation = "Dynamic"
  }

  tags = {
    Environment = "Lab"
    Project     = "AD-Lab"
    Role        = "Workstation"
  }
}

resource "azurerm_windows_virtual_machine" "workstation" {
  count               = var.workstation_count
  name                = "${var.workstation_name_prefix}${format("%02d", count.index + 1)}"
  resource_group_name = azurerm_resource_group.ad_lab.name
  location            = azurerm_resource_group.ad_lab.location
  size                = local.final_workstation_vm_size
  admin_username      = var.admin_username
  admin_password      = var.admin_password
  priority            = var.use_spot_instances ? "Spot" : "Regular"
  eviction_policy     = var.use_spot_instances ? "Deallocate" : null
  max_bid_price       = var.use_spot_instances ? var.spot_max_bid_price : null
  network_interface_ids = [
    azurerm_network_interface.workstation[count.index].id,
  ]

  os_disk {
    caching              = "ReadWrite"
    storage_account_type = var.storage_account_type
  }

  dynamic "source_image_reference" {
    for_each = var.custom_workstation_image_id == null ? [1] : []
    content {
      publisher = var.workstation_image_publisher
      offer     = var.workstation_image_offer
      sku       = var.workstation_image_sku
      version   = var.workstation_image_version
    }
  }

  source_image_id = var.custom_workstation_image_id

  winrm_listener {
    protocol = var.winrm_protocol
  }

  tags = {
    Environment = var.environment_tag
    Project     = var.project_tag
    Role        = "Workstation"
    Index       = count.index
  }
}

resource "azurerm_network_interface" "server" {
  count               = var.server_count
  name                = "${var.server_nic_prefix}${format("%02d", count.index + 1)}-nic"
  location            = azurerm_resource_group.ad_lab.location
  resource_group_name = azurerm_resource_group.ad_lab.name

  ip_configuration {
    name                          = "internal"
    subnet_id                     = azurerm_subnet.servers.id
    private_ip_address_allocation = "Dynamic"
  }

  tags = {
    Environment = var.environment_tag
    Project     = var.project_tag
    Role        = "Server"
  }
}

resource "azurerm_windows_virtual_machine" "server" {
  count               = var.server_count
  name                = "${var.server_name_prefix}${format("%02d", count.index + 1)}"
  resource_group_name = azurerm_resource_group.ad_lab.name
  location            = azurerm_resource_group.ad_lab.location
  size                = var.server_vm_size
  admin_username      = var.admin_username
  admin_password      = var.admin_password
  priority            = var.use_spot_instances ? "Spot" : "Regular"
  eviction_policy     = var.use_spot_instances ? "Deallocate" : null
  max_bid_price       = var.use_spot_instances ? var.spot_max_bid_price : null
  network_interface_ids = [
    azurerm_network_interface.server[count.index].id,
  ]

  os_disk {
    caching              = "ReadWrite"
    storage_account_type = var.storage_account_type
  }

  source_image_reference {
    publisher = var.server_image_publisher
    offer     = var.server_image_offer
    sku       = var.server_image_sku
    version   = var.server_image_version
  }

  winrm_listener {
    protocol = var.winrm_protocol
  }

  tags = {
    Environment = var.environment_tag
    Project     = var.project_tag
    Role        = "Server"
    Index       = count.index
    ServerRoles = join(",", var.server_roles)
  }
}

resource "azurerm_virtual_machine_extension" "dc_winrm_config" {
  count                = var.domain_controller_count
  name                 = "winrm-config-dc${count.index + 1}"
  virtual_machine_id   = azurerm_windows_virtual_machine.dc[count.index].id
  publisher            = "Microsoft.Compute"
  type                 = "CustomScriptExtension"
  type_handler_version = "1.10"

  lifecycle {
    ignore_changes = [settings]
  }

  settings = <<SETTINGS
    {
      "commandToExecute": "powershell -ExecutionPolicy Unrestricted -Command \"Enable-PSRemoting -Force; $firewallParams = @{Action='Allow'; Description='Inbound rule for Windows Remote Management via WS-Management. [TCP ${var.winrm_port}]'; Direction='Inbound'; DisplayName='Windows Remote Management (HTTP-In)'; LocalPort=${var.winrm_port}; Profile='Any'; Protocol='TCP'}; New-NetFirewallRule @firewallParams; $tokenFilterParams = @{Path='HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Policies\\\\System'; Name='LocalAccountTokenFilterPolicy'; Value=1; PropertyType='DWORD'; Force=$true}; New-ItemProperty @tokenFilterParams; winrm set winrm/config/service/auth '@{Basic=\\\"${var.winrm_auth_basic}\\\"}'; winrm set winrm/config/service '@{AllowUnencrypted=\\\"${var.winrm_allow_unencrypted}\\\"}';\""
    }
  SETTINGS

  timeouts {
    create = "5m"
    read   = "2m"
    update = "5m"
    delete = "2m"
  }

}

resource "azurerm_virtual_machine_extension" "workstation_winrm_config" {
  count                = var.workstation_count
  name                 = "winrm-config-wks${count.index + 1}"
  virtual_machine_id   = azurerm_windows_virtual_machine.workstation[count.index].id
  publisher            = "Microsoft.Compute"
  type                 = "CustomScriptExtension"
  type_handler_version = "1.10"

  lifecycle {
    ignore_changes = [settings]
  }

  settings = <<SETTINGS
    {
      "commandToExecute": "powershell -ExecutionPolicy Unrestricted -Command \"Get-NetConnectionProfile | Where-Object { $_.NetworkCategory -eq 'Public' } | Set-NetConnectionProfile -NetworkCategory Private; Enable-PSRemoting -Force; Set-Item WSMan:\\localhost\\Service\\AllowUnencrypted -Value ${var.winrm_allow_unencrypted}; Set-Item WSMan:\\localhost\\Service\\Auth\\Basic -Value ${var.winrm_auth_basic}; if (-not (Get-NetFirewallRule -Name 'WinRM-HTTP-In-TCP' -ErrorAction SilentlyContinue)) { New-NetFirewallRule -Name 'WinRM-HTTP-In-TCP' -DisplayName 'WinRM over HTTP' -Description 'Allows WinRM over HTTP' -Profile Any -Direction Inbound -Action Allow -Protocol TCP -LocalPort ${var.winrm_port} }\""
    }
  SETTINGS

  timeouts {
    create = "5m"
    read   = "2m"
    update = "5m"
    delete = "2m"
  }

}

resource "azurerm_virtual_machine_extension" "server_winrm_config" {
  count                = var.server_count
  name                 = "winrm-config-srv${count.index + 1}"
  virtual_machine_id   = azurerm_windows_virtual_machine.server[count.index].id
  publisher            = "Microsoft.Compute"
  type                 = "CustomScriptExtension"
  type_handler_version = "1.10"

  lifecycle {
    ignore_changes = [settings]
  }

  settings = <<SETTINGS
    {
      "commandToExecute": "powershell -ExecutionPolicy Unrestricted -Command \"Enable-PSRemoting -Force; $firewallParams = @{Action='Allow'; Description='Inbound rule for Windows Remote Management via WS-Management. [TCP ${var.winrm_port}]'; Direction='Inbound'; DisplayName='Windows Remote Management (HTTP-In)'; LocalPort=${var.winrm_port}; Profile='Any'; Protocol='TCP'}; New-NetFirewallRule @firewallParams; $tokenFilterParams = @{Path='HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Policies\\\\System'; Name='LocalAccountTokenFilterPolicy'; Value=1; PropertyType='DWORD'; Force=$true}; New-ItemProperty @tokenFilterParams; winrm set winrm/config/service/auth '@{Basic=\\\"${var.winrm_auth_basic}\\\"}'; winrm set winrm/config/service '@{AllowUnencrypted=\\\"${var.winrm_allow_unencrypted}\\\"}';\""
    }
  SETTINGS

  timeouts {
    create = "5m"
    read   = "2m"
    update = "5m"
    delete = "2m"
  }

}
