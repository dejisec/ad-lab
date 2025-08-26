"""Configuration management for AD Lab."""

import json
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class Config(BaseSettings):
    """Configuration for AD Lab deployment."""

    # ============================================================================
    # AZURE CONFIGURATION
    # ============================================================================
    resource_group_name: str = Field(
        default="ad-lab-rg", description="Azure resource group name"
    )
    location: str = Field(default="East US", description="Azure region")
    fallback_locations: str = Field(
        default="East US,West US 2,Central US,West Europe,North Europe,Southeast Asia",
        description="Comma-separated list of fallback regions",
    )
    environment_tag: str = Field(default="Lab", description="Environment tag")
    project_tag: str = Field(default="AD-Lab", description="Project tag")

    # ============================================================================
    # DOMAIN CONFIGURATION
    # ============================================================================
    domain_name: str = Field(
        default="mancity.local", description="Active Directory domain name"
    )
    domain_netbios_name: str = Field(
        default="MANCITY", description="Domain NetBIOS name"
    )
    lab_dns_zone: str = Field(default="lab.local", description="Lab DNS zone name")

    # ============================================================================
    # VM SCALING CONFIGURATION
    # ============================================================================
    domain_controller_count: int = Field(
        default=1, description="Number of domain controllers (1-3)"
    )
    workstation_count: int = Field(
        default=2, description="Number of workstations (1-10)"
    )
    server_count: int = Field(
        default=0, description="Number of additional servers (0-5)"
    )
    server_roles: str = Field(
        default="",
        description="Comma-separated server roles: dns,dhcp,fileserver,iis,sql,exchange",
    )

    # ============================================================================
    # AUTHENTICATION CONFIGURATION
    # ============================================================================
    admin_username: str = Field(
        default="ad-lab-admin", description="Administrator username"
    )
    admin_password: str = Field(default="", description="Administrator password")
    domain_user_password: str = Field(
        default="DefaultUser123!", description="Default password for domain users"
    )
    domain_users_json: str = Field(
        default='[{"identity":"phil.foden","firstname":"Phil","surname":"Foden"},{"identity":"jeremy.doku","firstname":"Jeremy","surname":"Doku"}]',
        description="Domain users in JSON format",
    )

    # ============================================================================
    # NETWORK CONFIGURATION
    # ============================================================================
    vnet_name: str = Field(default="ad-lab-vnet", description="Virtual network name")
    vnet_address_space: str = Field(
        default="10.0.0.0/16", description="Virtual network address space"
    )

    # Subnet Configuration
    dc_subnet_name: str = Field(
        default="domain-controllers-subnet",
        description="Domain controllers subnet name",
    )
    dc_subnet_prefix: str = Field(
        default="10.0.1.0/24", description="Domain controllers subnet"
    )
    workstation_subnet_name: str = Field(
        default="workstations-subnet", description="Workstations subnet name"
    )
    workstation_subnet_prefix: str = Field(
        default="10.0.2.0/24", description="Workstations subnet"
    )
    jumpbox_subnet_name: str = Field(
        default="jumpbox-subnet", description="Jumpbox subnet name"
    )
    jumpbox_subnet_prefix: str = Field(
        default="10.0.3.0/24", description="Jumpbox subnet"
    )
    server_subnet_prefix: str = Field(
        default="10.0.4.0/24", description="Server subnet"
    )

    # Static IP Configuration
    dc_private_ip: str = Field(
        default="10.0.1.10", description="Domain controller private IP"
    )
    workstation_private_ip: str = Field(
        default="10.0.2.10", description="Workstation private IP"
    )
    jumpbox_private_ip: str = Field(
        default="10.0.3.20", description="Jumpbox private IP"
    )
    source_ssh_ip: str = Field(default="203.22.1.34", description="Source SSH IP")

    # DNS Configuration
    primary_dns_server: str = Field(
        default="168.63.129.16", description="Primary DNS server"
    )
    secondary_dns_server: str = Field(
        default="8.8.8.8", description="Secondary DNS server"
    )
    dns_forwarder_primary: str = Field(
        default="8.8.8.8", description="Primary DNS forwarder"
    )
    dns_forwarder_secondary: str = Field(
        default="8.8.4.4", description="Secondary DNS forwarder"
    )

    # DHCP Configuration
    dhcp_scope_id: str = Field(default="10.0.0.0", description="DHCP scope ID")
    dhcp_scope_name: str = Field(default="Lab Network", description="DHCP scope name")
    dhcp_start_range: str = Field(default="10.0.5.100", description="DHCP start range")
    dhcp_end_range: str = Field(default="10.0.5.200", description="DHCP end range")
    dhcp_subnet_mask: str = Field(
        default="255.255.255.0", description="DHCP subnet mask"
    )
    dhcp_scope_network: str = Field(
        default="10.0.5.0", description="DHCP scope network"
    )
    dhcp_router_ip: str = Field(default="10.0.5.1", description="DHCP router IP")

    # Network Security Groups
    dc_nsg_name: str = Field(
        default="domain-controllers-nsg", description="Domain controllers NSG name"
    )
    workstation_nsg_name: str = Field(
        default="workstations-nsg", description="Workstations NSG name"
    )
    jumpbox_nsg_name: str = Field(default="jumpbox-nsg", description="Jumpbox NSG name")
    server_nsg_name: str = Field(default="servers-nsg", description="Servers NSG name")

    # Network Ports
    ad_ldap_port: int = Field(default=389, description="AD LDAP port")
    ad_ldaps_port: int = Field(default=636, description="AD LDAPS port")
    ad_global_catalog_port: int = Field(
        default=3268, description="AD Global Catalog port"
    )
    ad_global_catalog_ssl_port: int = Field(
        default=3269, description="AD Global Catalog SSL port"
    )
    rdp_port: int = Field(default=3389, description="RDP port")
    winrm_port: int = Field(default=5985, description="WinRM port")
    winrm_protocol: str = Field(
        default="Http", description="WinRM protocol (Http or Https)"
    )
    winrm_auth_basic: str = Field(
        default="true", description="Enable WinRM Basic authentication"
    )
    winrm_allow_unencrypted: str = Field(
        default="true", description="Allow WinRM unencrypted connections"
    )
    use_dynamic_ips: bool = Field(
        default=False, description="Use dynamic IP allocation for VMs"
    )
    ssh_port: int = Field(default=22, description="SSH port")
    intranet_port: int = Field(default=8080, description="Intranet web server port")
    apps_port: int = Field(default=8081, description="Apps web server port")

    # ============================================================================
    # VM NAMING CONFIGURATION
    # ============================================================================
    dc_name_prefix: str = Field(
        default="Etihad-DC", description="Domain controller name prefix"
    )
    dc_nic_prefix: str = Field(
        default="etihad-dc", description="Domain controller NIC prefix"
    )
    workstation_name_prefix: str = Field(
        default="Doku-PC", description="Workstation name prefix"
    )
    workstation_nic_prefix: str = Field(
        default="doku-pc", description="Workstation NIC prefix"
    )
    server_name_prefix: str = Field(default="Server", description="Server name prefix")
    server_nic_prefix: str = Field(default="server", description="Server NIC prefix")

    # ============================================================================
    # VM SIZE AND PERFORMANCE CONFIGURATION
    # ============================================================================
    # VM Sizes
    dc_vm_size: str = Field(
        default="Standard_B2s", description="Domain controller VM size"
    )
    workstation_vm_size: str = Field(
        default="Standard_B2s", description="Workstation VM size"
    )
    server_vm_size: str = Field(default="Standard_B2s", description="Server VM size")
    jumpbox_vm_size: str = Field(default="Standard_B1s", description="Jumpbox VM size")

    # Storage Configuration
    storage_account_type: str = Field(
        default="Premium_LRS", description="Storage account type"
    )
    jumpbox_storage_account_type: str = Field(
        default="Standard_LRS", description="Jumpbox storage account type"
    )

    # Spot Instance Configuration
    use_spot_instances: bool = Field(
        default=True, description="Use spot instances for cost savings"
    )
    spot_max_bid_price: float = Field(
        default=-1, description="Maximum bid price for spot instances"
    )

    # VM Size Fallback Options
    dc_vm_size_priority: str = Field(
        default="Standard_B2s,Standard_B2ms,Standard_D2s_v3,Standard_DS2_v2,Standard_A2_v2",
        description="Comma-separated priority list of DC VM sizes",
    )
    workstation_vm_size_priority: str = Field(
        default="Standard_B2s,Standard_B2ms,Standard_D2s_v3,Standard_DS2_v2,Standard_A2_v2",
        description="Comma-separated priority list of workstation VM sizes",
    )
    server_vm_size_priority: str = Field(
        default="Standard_B2s,Standard_B2ms,Standard_D2s_v3,Standard_DS2_v2,Standard_A2_v2",
        description="Comma-separated priority list of server VM sizes",
    )

    # ============================================================================
    # VM IMAGE CONFIGURATION
    # ============================================================================
    # Domain Controller Images
    dc_image_publisher: str = Field(
        default="MicrosoftWindowsServer", description="DC image publisher"
    )
    dc_image_offer: str = Field(default="WindowsServer", description="DC image offer")
    dc_image_sku: str = Field(default="2019-Datacenter", description="DC image SKU")
    dc_image_version: str = Field(default="latest", description="DC image version")

    # Workstation Images
    workstation_image_publisher: str = Field(
        default="MicrosoftWindowsDesktop", description="Workstation image publisher"
    )
    workstation_image_offer: str = Field(
        default="windows-11", description="Workstation image offer"
    )
    workstation_image_sku: str = Field(
        default="win11-24h2-pro", description="Workstation image SKU"
    )
    workstation_image_version: str = Field(
        default="latest", description="Workstation image version"
    )

    # Server Images
    server_image_publisher: str = Field(
        default="MicrosoftWindowsServer", description="Server image publisher"
    )
    server_image_offer: str = Field(
        default="WindowsServer", description="Server image offer"
    )
    server_image_sku: str = Field(
        default="2019-Datacenter", description="Server image SKU"
    )
    server_image_version: str = Field(
        default="latest", description="Server image version"
    )

    # Jumpbox Images
    jumpbox_image_publisher: str = Field(
        default="Canonical", description="Jumpbox image publisher"
    )
    jumpbox_image_offer: str = Field(
        default="0001-com-ubuntu-server-focal", description="Jumpbox image offer"
    )
    jumpbox_image_sku: str = Field(default="20_04-lts", description="Jumpbox image SKU")
    jumpbox_image_version: str = Field(
        default="latest", description="Jumpbox image version"
    )

    # Custom Images (optional)
    custom_dc_image_id: str | None = Field(
        default=None, description="Custom DC image ID"
    )
    custom_workstation_image_id: str | None = Field(
        default=None, description="Custom workstation image ID"
    )
    custom_server_image_id: str | None = Field(
        default=None, description="Custom server image ID"
    )

    # ============================================================================
    # JUMPBOX CONFIGURATION
    # ============================================================================
    jumpbox_admin_username: str = Field(
        default="azureuser", description="Jumpbox admin username"
    )
    ssh_public_key_path: str = Field(
        default="~/.ssh/id_rsa.pub", description="SSH public key path"
    )

    # ============================================================================
    # FILE SYSTEM AND APPLICATION CONFIGURATION
    # ============================================================================
    # File Server Paths
    shares_base_path: str = Field(
        default="C:\\Shares", description="Base path for file shares"
    )
    shares_public_path: str = Field(
        default="C:\\Shares\\Public", description="Public share path"
    )
    shares_departments_path: str = Field(
        default="C:\\Shares\\Departments", description="Departments share path"
    )
    share_names_json: str = Field(
        default='["Public","IT","HR","Finance","Users"]',
        description="Share names in JSON format",
    )

    # Web Server Paths
    iis_root_path: str = Field(
        default="C:\\inetpub\\wwwroot", description="IIS root path"
    )
    iis_logs_path: str = Field(default="C:\\Logs\\IIS", description="IIS logs path")
    intranet_path: str = Field(
        default="C:\\inetpub\\wwwroot\\intranet", description="Intranet path"
    )
    apps_path: str = Field(
        default="C:\\inetpub\\wwwroot\\apps", description="Apps path"
    )

    # ============================================================================
    # ANSIBLE CONFIGURATION
    # ============================================================================
    ansible_winrm_operation_timeout: int = Field(
        default=60, description="Ansible WinRM operation timeout"
    )
    ansible_winrm_read_timeout: int = Field(
        default=90, description="Ansible WinRM read timeout"
    )
    ansible_winrm_port: int = Field(default=5985, description="Ansible WinRM port")
    ansible_winrm_scheme: str = Field(
        default="http", description="Ansible WinRM scheme"
    )
    ansible_winrm_transport: str = Field(
        default="basic", description="Ansible WinRM transport"
    )

    # ============================================================================
    # DEPLOYMENT CONFIGURATION
    # ============================================================================
    connectivity_test_max_attempts: int = Field(
        default=30, description="Maximum connectivity test attempts"
    )
    connectivity_test_timeout: int = Field(
        default=5, description="Connectivity test timeout"
    )
    workstation_deployment_batch_size: int = Field(
        default=3, description="Workstation deployment batch size"
    )
    server_deployment_batch_size: int = Field(
        default=1, description="Server deployment batch size"
    )

    # Legacy Configuration (for backward compatibility)
    terraform_dir: Path = Field(
        default=Path("terraform"), description="Terraform working directory"
    )
    ansible_dir: Path = Field(default=Path("ansible"), description="Ansible directory")
    inventory_file: Path = Field(
        default=Path("ansible/inventory.yml"), description="Ansible inventory file"
    )
    vm_startup_timeout: int = Field(
        default=600, description="VM startup timeout in seconds"
    )
    ad_installation_timeout: int = Field(
        default=900, description="AD installation timeout in seconds"
    )
    domain_join_timeout: int = Field(
        default=300, description="Domain join timeout in seconds"
    )
    max_retries: int = Field(default=3, description="Maximum retry attempts")
    retry_delay: int = Field(default=60, description="Delay between retries in seconds")
    log_level: str = Field(default="INFO", description="Logging level")
    log_file: Path | None = Field(default=None, description="Log file path")

    @field_validator("admin_password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate admin password strength."""
        if v == "":  # Allow empty password for initial config loading
            return v
        if len(v) < 12:
            raise ValueError("Password must be at least 12 characters long")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v

    @field_validator("domain_name")
    @classmethod
    def validate_domain_name(cls, v: str) -> str:
        """Validate domain name format."""
        if not v.endswith(".local"):
            raise ValueError("Domain name must end with .local")
        return v

    @field_validator("domain_controller_count")
    @classmethod
    def validate_dc_count(cls, v: int) -> int:
        """Validate domain controller count."""
        if not 1 <= v <= 3:
            raise ValueError("Domain controller count must be between 1 and 3")
        return v

    @field_validator("workstation_count")
    @classmethod
    def validate_workstation_count(cls, v: int) -> int:
        """Validate workstation count."""
        if not 1 <= v <= 10:
            raise ValueError("Workstation count must be between 1 and 10")
        return v

    @field_validator("server_count")
    @classmethod
    def validate_server_count(cls, v: int) -> int:
        """Validate server count."""
        if not 0 <= v <= 5:
            raise ValueError("Server count must be between 0 and 5")
        return v

    def get_dc_vm_size_list(self) -> list[str]:
        """Get DC VM size priority as a list."""
        return [size.strip() for size in self.dc_vm_size_priority.split(",")]

    def get_workstation_vm_size_list(self) -> list[str]:
        """Get workstation VM size priority as a list."""
        return [size.strip() for size in self.workstation_vm_size_priority.split(",")]

    def get_server_vm_size_list(self) -> list[str]:
        """Get server VM size priority as a list."""
        return [size.strip() for size in self.server_vm_size_priority.split(",")]

    def get_fallback_locations_list(self) -> list[str]:
        """Get fallback locations as a list."""
        return [loc.strip() for loc in self.fallback_locations.split(",")]

    def get_server_roles_list(self) -> list[str]:
        """Get enabled server roles as a list."""
        if not self.server_roles:
            return []
        return [role.strip() for role in self.server_roles.split(",")]

    def get_domain_users_list(self) -> list[dict[str, str]]:
        """Get domain users as a list of dictionaries."""
        try:
            users = json.loads(self.domain_users_json)
            for user in users:
                if "password" not in user:
                    user["password"] = self.domain_user_password
            return users  # type: ignore[no-any-return]
        except json.JSONDecodeError:
            return []

    def get_share_names_list(self) -> list[str]:
        """Get share names as a list."""
        try:
            return json.loads(self.share_names_json)  # type: ignore[no-any-return]
        except json.JSONDecodeError:
            return ["Public", "IT", "HR", "Finance", "Users"]

    def calculate_ip_address(self, base_ip: str, offset: int) -> str:
        """Calculate IP address with offset."""
        import ipaddress

        base = ipaddress.IPv4Address(base_ip)
        return str(base + offset)

    def get_dc_ips(self) -> list[str]:
        """Get IP addresses for domain controllers."""
        return [
            self.calculate_ip_address(self.dc_private_ip, i)
            for i in range(self.domain_controller_count)
        ]

    def get_workstation_ips(self) -> list[str]:
        """Get IP addresses for workstations."""
        return [
            self.calculate_ip_address(self.workstation_private_ip, i)
            for i in range(self.workstation_count)
        ]

    def get_server_ips(self) -> list[str]:
        """Get IP addresses for additional servers."""
        base_ip = "10.0.4.10"  # Default server IP range start
        return [self.calculate_ip_address(base_ip, i) for i in range(self.server_count)]

    def get_terraform_vars(self) -> dict:
        """Get Terraform variables as a dictionary."""
        return {
            # Basic Configuration
            "admin_username": self.admin_username,
            "admin_password": self.admin_password,
            "domain_name": self.domain_name,
            "domain_netbios_name": self.domain_netbios_name,
            "location": self.location,
            "resource_group_name": self.resource_group_name,
            # Network Configuration
            "vnet_name": self.vnet_name,
            "vnet_address_space": self.vnet_address_space,
            "dc_subnet_name": self.dc_subnet_name,
            "dc_subnet_prefix": self.dc_subnet_prefix,
            "workstation_subnet_name": self.workstation_subnet_name,
            "workstation_subnet_prefix": self.workstation_subnet_prefix,
            "jumpbox_subnet_name": self.jumpbox_subnet_name,
            "jumpbox_subnet_prefix": self.jumpbox_subnet_prefix,
            "server_subnet_prefix": self.server_subnet_prefix,
            # IP Configuration
            "dc_private_ip": self.dc_private_ip,
            "workstation_private_ip": self.workstation_private_ip,
            "jumpbox_private_ip": self.jumpbox_private_ip,
            "source_ssh_ip": self.source_ssh_ip,
            # DNS Configuration
            "primary_dns_server": self.primary_dns_server,
            "secondary_dns_server": self.secondary_dns_server,
            # NSG Configuration
            "dc_nsg_name": self.dc_nsg_name,
            "workstation_nsg_name": self.workstation_nsg_name,
            "jumpbox_nsg_name": self.jumpbox_nsg_name,
            "server_nsg_name": self.server_nsg_name,
            # VM Naming
            "dc_name_prefix": self.dc_name_prefix,
            "dc_nic_prefix": self.dc_nic_prefix,
            "workstation_name_prefix": self.workstation_name_prefix,
            "workstation_nic_prefix": self.workstation_nic_prefix,
            "server_name_prefix": self.server_name_prefix,
            "server_nic_prefix": self.server_nic_prefix,
            # VM Configuration
            "dc_vm_size": self.dc_vm_size,
            "workstation_vm_size": self.workstation_vm_size,
            "server_vm_size": self.server_vm_size,
            "jumpbox_vm_size": self.jumpbox_vm_size,
            "storage_account_type": self.storage_account_type,
            "jumpbox_storage_account_type": self.jumpbox_storage_account_type,
            "use_spot_instances": self.use_spot_instances,
            "spot_max_bid_price": self.spot_max_bid_price,
            # VM Images
            "dc_image_publisher": self.dc_image_publisher,
            "dc_image_offer": self.dc_image_offer,
            "dc_image_sku": self.dc_image_sku,
            "dc_image_version": self.dc_image_version,
            "workstation_image_publisher": self.workstation_image_publisher,
            "workstation_image_offer": self.workstation_image_offer,
            "workstation_image_sku": self.workstation_image_sku,
            "workstation_image_version": self.workstation_image_version,
            "server_image_publisher": self.server_image_publisher,
            "server_image_offer": self.server_image_offer,
            "server_image_sku": self.server_image_sku,
            "server_image_version": self.server_image_version,
            "jumpbox_image_publisher": self.jumpbox_image_publisher,
            "jumpbox_image_offer": self.jumpbox_image_offer,
            "jumpbox_image_sku": self.jumpbox_image_sku,
            "jumpbox_image_version": self.jumpbox_image_version,
            # Custom Images
            "custom_dc_image_id": self.custom_dc_image_id,
            "custom_workstation_image_id": self.custom_workstation_image_id,
            "custom_server_image_id": self.custom_server_image_id,
            # Jumpbox Configuration
            "jumpbox_admin_username": self.jumpbox_admin_username,
            "ssh_public_key_path": str(Path(self.ssh_public_key_path).expanduser()),
            # Fallback Configuration
            "dc_vm_size_priority": self.get_dc_vm_size_list(),
            "workstation_vm_size_priority": self.get_workstation_vm_size_list(),
            "server_vm_size_priority": self.get_server_vm_size_list(),
            "fallback_locations": self.get_fallback_locations_list(),
            # Scalability Configuration
            "domain_controller_count": self.domain_controller_count,
            "workstation_count": self.workstation_count,
            "server_count": self.server_count,
            "server_roles": self.get_server_roles_list(),
            # Tags
            "environment_tag": self.environment_tag,
            "project_tag": self.project_tag,
            # Port Configuration
            "rdp_port": self.rdp_port,
            "winrm_port": self.winrm_port,
            "winrm_protocol": self.winrm_protocol,
            "winrm_auth_basic": self.winrm_auth_basic,
            "winrm_allow_unencrypted": self.winrm_allow_unencrypted,
            "use_dynamic_ips": self.use_dynamic_ips,
            "ssh_port": self.ssh_port,
            "ad_ldap_port": self.ad_ldap_port,
            "ad_ldaps_port": self.ad_ldaps_port,
            "ad_global_catalog_port": self.ad_global_catalog_port,
            "ad_global_catalog_ssl_port": self.ad_global_catalog_ssl_port,
        }

    def create_terraform_tfvars(self, tfvars_path: Path) -> None:
        """Create terraform.tfvars file from configuration."""
        vars_dict = self.get_terraform_vars()

        if "ssh_public_key_path" in vars_dict and vars_dict["ssh_public_key_path"]:
            vars_dict["ssh_public_key_path"] = str(
                Path(vars_dict["ssh_public_key_path"]).expanduser()
            )

        tfvars_content = f"""# Terraform variables generated from environment configuration
# This file is auto-generated. Edit .env file to change values.

# Basic Configuration
admin_username = "{vars_dict['admin_username']}"
admin_password = "{vars_dict['admin_password']}"
domain_name = "{vars_dict['domain_name']}"
domain_netbios_name = "{vars_dict['domain_netbios_name']}"
location = "{vars_dict['location']}"
resource_group_name = "{vars_dict['resource_group_name']}"

# Network Configuration
vnet_name = "{vars_dict['vnet_name']}"
vnet_address_space = "{vars_dict['vnet_address_space']}"
dc_subnet_name = "{vars_dict['dc_subnet_name']}"
dc_subnet_prefix = "{vars_dict['dc_subnet_prefix']}"
workstation_subnet_name = "{vars_dict['workstation_subnet_name']}"
workstation_subnet_prefix = "{vars_dict['workstation_subnet_prefix']}"
jumpbox_subnet_name = "{vars_dict['jumpbox_subnet_name']}"
jumpbox_subnet_prefix = "{vars_dict['jumpbox_subnet_prefix']}"
server_subnet_prefix = "{vars_dict['server_subnet_prefix']}"

# IP Configuration
dc_private_ip = "{vars_dict['dc_private_ip']}"
workstation_private_ip = "{vars_dict['workstation_private_ip']}"
jumpbox_private_ip = "{vars_dict['jumpbox_private_ip']}"
source_ssh_ip = "{vars_dict['source_ssh_ip']}"

# DNS Configuration
primary_dns_server = "{vars_dict['primary_dns_server']}"
secondary_dns_server = "{vars_dict['secondary_dns_server']}"

# NSG Configuration
dc_nsg_name = "{vars_dict['dc_nsg_name']}"
workstation_nsg_name = "{vars_dict['workstation_nsg_name']}"
jumpbox_nsg_name = "{vars_dict['jumpbox_nsg_name']}"
server_nsg_name = "{vars_dict['server_nsg_name']}"

# VM Naming
dc_name_prefix = "{vars_dict['dc_name_prefix']}"
dc_nic_prefix = "{vars_dict['dc_nic_prefix']}"
workstation_name_prefix = "{vars_dict['workstation_name_prefix']}"
workstation_nic_prefix = "{vars_dict['workstation_nic_prefix']}"
server_name_prefix = "{vars_dict['server_name_prefix']}"
server_nic_prefix = "{vars_dict['server_nic_prefix']}"

# VM Configuration
dc_vm_size = "{vars_dict['dc_vm_size']}"
workstation_vm_size = "{vars_dict['workstation_vm_size']}"
server_vm_size = "{vars_dict['server_vm_size']}"
jumpbox_vm_size = "{vars_dict['jumpbox_vm_size']}"
storage_account_type = "{vars_dict['storage_account_type']}"
jumpbox_storage_account_type = "{vars_dict['jumpbox_storage_account_type']}"
use_spot_instances = {str(vars_dict['use_spot_instances']).lower()}
spot_max_bid_price = {vars_dict['spot_max_bid_price']}

# VM Images
dc_image_publisher = "{vars_dict['dc_image_publisher']}"
dc_image_offer = "{vars_dict['dc_image_offer']}"
dc_image_sku = "{vars_dict['dc_image_sku']}"
dc_image_version = "{vars_dict['dc_image_version']}"
workstation_image_publisher = "{vars_dict['workstation_image_publisher']}"
workstation_image_offer = "{vars_dict['workstation_image_offer']}"
workstation_image_sku = "{vars_dict['workstation_image_sku']}"
workstation_image_version = "{vars_dict['workstation_image_version']}"
server_image_publisher = "{vars_dict['server_image_publisher']}"
server_image_offer = "{vars_dict['server_image_offer']}"
server_image_sku = "{vars_dict['server_image_sku']}"
server_image_version = "{vars_dict['server_image_version']}"
jumpbox_image_publisher = "{vars_dict['jumpbox_image_publisher']}"
jumpbox_image_offer = "{vars_dict['jumpbox_image_offer']}"
jumpbox_image_sku = "{vars_dict['jumpbox_image_sku']}"
jumpbox_image_version = "{vars_dict['jumpbox_image_version']}"

# Custom Images
custom_dc_image_id = {f'"{vars_dict["custom_dc_image_id"]}"' if vars_dict["custom_dc_image_id"] else 'null'}
custom_workstation_image_id = {f'"{vars_dict["custom_workstation_image_id"]}"' if vars_dict["custom_workstation_image_id"] else 'null'}
custom_server_image_id = {f'"{vars_dict["custom_server_image_id"]}"' if vars_dict["custom_server_image_id"] else 'null'}

# Jumpbox Configuration
jumpbox_admin_username = "{vars_dict['jumpbox_admin_username']}"
ssh_public_key_path = "{vars_dict['ssh_public_key_path']}"

# Fallback Configuration
dc_vm_size_priority = {json.dumps(vars_dict['dc_vm_size_priority'])}
workstation_vm_size_priority = {json.dumps(vars_dict['workstation_vm_size_priority'])}
server_vm_size_priority = {json.dumps(vars_dict['server_vm_size_priority'])}
fallback_locations = {json.dumps(vars_dict['fallback_locations'])}

# Scalability Configuration
domain_controller_count = {vars_dict['domain_controller_count']}
workstation_count = {vars_dict['workstation_count']}
server_count = {vars_dict['server_count']}
server_roles = {json.dumps(vars_dict['server_roles'])}

# Tags
environment_tag = "{vars_dict['environment_tag']}"
project_tag = "{vars_dict['project_tag']}"

# Port Configuration
rdp_port = {vars_dict['rdp_port']}
winrm_port = {vars_dict['winrm_port']}
ssh_port = {vars_dict['ssh_port']}
ad_ldap_port = {vars_dict['ad_ldap_port']}
ad_ldaps_port = {vars_dict['ad_ldaps_port']}
ad_global_catalog_port = {vars_dict['ad_global_catalog_port']}
ad_global_catalog_ssl_port = {vars_dict['ad_global_catalog_ssl_port']}
"""
        tfvars_path.write_text(tfvars_content)

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }
