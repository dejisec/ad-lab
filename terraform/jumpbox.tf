resource "azurerm_network_interface" "jumpbox" {
  name                = "jumpbox-nic"
  location            = azurerm_resource_group.ad_lab.location
  resource_group_name = azurerm_resource_group.ad_lab.name

  ip_configuration {
    name                          = "internal"
    subnet_id                     = azurerm_subnet.jumpbox.id
    private_ip_address_allocation = "Static"
    private_ip_address            = var.jumpbox_private_ip
    public_ip_address_id          = azurerm_public_ip.jumpbox.id
  }

  tags = {
    Environment = var.environment_tag
    Project     = var.project_tag
    Role        = "Jumpbox"
  }
}

resource "azurerm_public_ip" "jumpbox" {
  name                = "jumpbox-pip"
  location            = azurerm_resource_group.ad_lab.location
  resource_group_name = azurerm_resource_group.ad_lab.name
  allocation_method   = "Static"
  sku                 = "Standard"
  tags = {
    Environment = var.environment_tag
    Project     = var.project_tag
  }
}

resource "azurerm_linux_virtual_machine" "jumpbox" {
  name                = "jumpbox"
  resource_group_name = azurerm_resource_group.ad_lab.name
  location            = azurerm_resource_group.ad_lab.location
  size                = var.jumpbox_vm_size
  admin_username      = var.jumpbox_admin_username
  network_interface_ids = [
    azurerm_network_interface.jumpbox.id,
  ]

  admin_ssh_key {
    username   = var.jumpbox_admin_username
    public_key = file(pathexpand(var.ssh_public_key_path))
  }

  os_disk {
    caching              = "ReadWrite"
    storage_account_type = var.jumpbox_storage_account_type
  }

  source_image_reference {
    publisher = var.jumpbox_image_publisher
    offer     = var.jumpbox_image_offer
    sku       = var.jumpbox_image_sku
    version   = var.jumpbox_image_version
  }

  tags = {
    Environment = var.environment_tag
    Project     = var.project_tag
    Role        = "Jumpbox"
  }

  depends_on = [
    azurerm_network_interface.jumpbox,
    azurerm_public_ip.jumpbox
  ]
}
