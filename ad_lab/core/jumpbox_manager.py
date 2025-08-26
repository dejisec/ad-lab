"""Jumpbox-based Ansible deployment management."""

import asyncio
import subprocess
from pathlib import Path

from loguru import logger
from rich.console import Console

from .config import Config


class JumpboxManager:
    """Manages Ansible deployment through the jumpbox."""

    def __init__(self, config: Config, console: Console):
        self.config = config
        self.console = console

    async def setup_jumpbox(self, jumpbox_ip: str, outputs: dict[str, str]) -> bool:
        """Setup Ansible on the jumpbox."""
        try:
            logger.info("Setting up Ansible on jumpbox...")

            await self._create_jumpbox_inventory(jumpbox_ip)

            if not await self._install_ansible_on_jumpbox(jumpbox_ip):
                return False

            if not await self._copy_ansible_files(jumpbox_ip):
                return False

            if not await self._create_env_file(jumpbox_ip, outputs):
                return False

            if not await self._setup_ansible_inventory(jumpbox_ip):
                return False

            return True

        except Exception as e:
            logger.error(f"Jumpbox setup failed: {e}")
            return False

    async def deploy_from_jumpbox(
        self, jumpbox_ip: str, outputs: dict[str, str]
    ) -> bool:
        """Deploy AD configuration from jumpbox."""
        try:
            logger.info("Deploying from jumpbox...")

            if not await self._test_connectivity(jumpbox_ip, outputs):
                return False

            self.console.print("Starting VM configuration...")

            # Deploy domain controller first (required for workstations to join domain)
            if not await self._deploy_domain_controller_from_jumpbox(jumpbox_ip):
                return False

            self.console.print(
                "Domain controller ready, starting workstation deployment..."
            )

            if not await self._deploy_workstation_from_jumpbox(jumpbox_ip):
                return False

            if await self._has_servers(jumpbox_ip):
                self.console.print("Starting server deployment...")
                if not await self._deploy_servers_from_jumpbox(jumpbox_ip):
                    return False

            return True

        except Exception as e:
            logger.error(f"Jumpbox deployment failed: {e}")
            return False

    async def _create_jumpbox_inventory(self, jumpbox_ip: str) -> None:
        """Create jumpbox inventory file."""
        inventory_content = f"""all:
  children:
    jumpboxes:
      hosts:
        jumpbox:
          ansible_host: "{jumpbox_ip}"
          ansible_user: azureuser
          ansible_ssh_private_key_file: ~/.ssh/id_rsa
          ansible_ssh_common_args: '-o StrictHostKeyChecking=no'
"""

        inventory_path = Path("ansible/jumpbox-inventory.yml")
        inventory_path.write_text(inventory_content)

    async def _install_ansible_on_jumpbox(self, jumpbox_ip: str) -> bool:
        """Install Ansible on the jumpbox."""
        try:
            setup_playbook = """---
- name: Setup Jumpbox
  hosts: jumpboxes
  become: true
  gather_facts: true

  tasks:
    - name: Update apt cache
      ansible.builtin.apt:
        update_cache: true
        cache_valid_time: 3600

    - name: Install required packages
      ansible.builtin.apt:
        name:
          - software-properties-common
          - python3-pip
          - git
          - netcat
        state: present

    - name: Add Ansible PPA
      ansible.builtin.apt_repository:
        repo: ppa:ansible/ansible
        state: present

    - name: Install Ansible
      ansible.builtin.apt:
        name: ansible
        state: present

    - name: Install Python dependencies
      ansible.builtin.pip:
        name:
          - pywinrm
          - requests
        state: present

    - name: Create Ansible cache directories
      ansible.builtin.file:
        path: "{{ item }}"
        state: directory
        mode: '0755'
      with_items:
        - /tmp/ansible_facts
        - /tmp/.ansible-cp

    - name: Install Ansible collections
      become: false
      ansible.builtin.command:
        cmd: ansible-galaxy collection install ansible.windows
      changed_when: false

    - name: Install community.windows collection
      become: false
      ansible.builtin.command:
        cmd: ansible-galaxy collection install community.windows
      changed_when: false

    - name: Install microsoft.ad collection
      become: false
      ansible.builtin.command:
        cmd: ansible-galaxy collection install microsoft.ad
      changed_when: false

    - name: Create ansible directory
      ansible.builtin.file:
        path: /home/azureuser/ansible
        state: directory
        owner: azureuser
        group: azureuser
        mode: '0755'
"""

            setup_path = Path("ansible/setup-jumpbox.yml")
            setup_path.write_text(setup_playbook)

            cmd = [
                "ansible-playbook",
                "-i",
                "ansible/jumpbox-inventory.yml",
                "ansible/setup-jumpbox.yml",
            ]

            result = await asyncio.create_subprocess_exec(
                *cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )

            stdout, stderr = await result.communicate()

            if result.returncode != 0:
                logger.error(f"Ansible setup failed: {stderr.decode()}")
                return False

            return True

        except Exception as e:
            logger.error(f"Failed to install Ansible on jumpbox: {e}")
            return False

    async def _copy_ansible_files(self, jumpbox_ip: str) -> bool:
        """Copy Ansible files to jumpbox."""
        try:
            ssh_cmd = f"ssh -o StrictHostKeyChecking=no azureuser@{jumpbox_ip} 'mkdir -p /tmp/ansible-files'"
            result = await asyncio.create_subprocess_shell(ssh_cmd)
            await result.communicate()

            scp_cmd = f"scp -o StrictHostKeyChecking=no -r ansible/* azureuser@{jumpbox_ip}:/tmp/ansible-files/"
            result = await asyncio.create_subprocess_shell(scp_cmd)
            await result.communicate()

            ssh_cmd = f"ssh -o StrictHostKeyChecking=no azureuser@{jumpbox_ip} 'cp -r /tmp/ansible-files/* ~/ansible/'"
            result = await asyncio.create_subprocess_shell(ssh_cmd)
            await result.communicate()

            return True

        except Exception as e:
            logger.error(f"Failed to copy Ansible files: {e}")
            return False

    async def _create_env_file(self, jumpbox_ip: str, outputs: dict[str, str]) -> bool:
        """Create environment file on jumpbox."""
        try:
            env_file = Path(".env")
            admin_password = ""
            if env_file.exists():
                for line in env_file.read_text().splitlines():
                    if line.startswith("ADMIN_PASSWORD="):
                        admin_password = line.split("=", 1)[1]
                        break

            env_content = f"""DC_PRIVATE_IP={outputs.get('domain_controller_private_ip', '')}
WORKSTATION_PRIVATE_IP={outputs.get('workstation_private_ip', '')}
ADMIN_USERNAME={outputs.get('admin_username', '')}
ADMIN_PASSWORD={admin_password}
DOMAIN_NAME={outputs.get('domain_name', '')}
DOMAIN_NETBIOS_NAME={outputs.get('domain_netbios_name', '')}
"""

            ssh_cmd = f"ssh -o StrictHostKeyChecking=no azureuser@{jumpbox_ip} 'cat > ~/ansible/ansible.env'"
            result = await asyncio.create_subprocess_shell(
                ssh_cmd, stdin=subprocess.PIPE
            )
            await result.communicate(input=env_content.encode())

            return True

        except Exception as e:
            logger.error(f"Failed to create env file: {e}")
            return False

    async def _setup_ansible_inventory(self, jumpbox_ip: str) -> bool:
        """Generate and copy dynamic Ansible inventory to jumpbox based on Terraform outputs."""
        try:
            import json
            from pathlib import Path

            # Find the inventory template file
            ansible_dir = Path(__file__).parent.parent.parent / "ansible"
            template_file = ansible_dir / "inventory-template.yml"

            if not template_file.exists():
                logger.error(f"Inventory template file not found: {template_file}")
                return False

            # Get Terraform outputs
            terraform_dir = Path(__file__).parent.parent.parent / "terraform"
            tf_output_cmd = f"cd {terraform_dir} && terraform output -json"

            result = await asyncio.create_subprocess_shell(
                tf_output_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            stdout, stderr = await result.communicate()

            if result.returncode != 0:
                logger.error(f"Failed to get Terraform outputs: {stderr.decode()}")
                return False

            tf_outputs = json.loads(stdout.decode())

            # Generate dynamic inventory content
            inventory_content = await self._create_dynamic_inventory(
                template_file, tf_outputs
            )

            # Copy dynamic inventory to jumpbox
            ssh_cmd = f"ssh -o StrictHostKeyChecking=no azureuser@{jumpbox_ip} 'cat > ~/ansible/inventory.yml'"
            result = await asyncio.create_subprocess_shell(
                ssh_cmd, stdin=subprocess.PIPE
            )

            await result.communicate(input=inventory_content.encode())

            if result.returncode != 0:
                logger.error("Failed to copy dynamic inventory to jumpbox")
                return False

            logger.info(
                "Generated and copied dynamic inventory to jumpbox successfully"
            )
            return True

        except Exception as e:
            logger.error(f"Failed to create dynamic inventory: {e}")
            return False

    async def _create_dynamic_inventory(
        self, template_file: Path, tf_outputs: dict[str, dict[str, str]]
    ) -> str:
        """Generate dynamic inventory content from template and Terraform outputs."""
        try:
            import json

            # Read the template
            template_content = template_file.read_text()

            # Parse VM outputs from Terraform first to get DC IP
            dc_vms = []
            workstation_vms = []
            server_vms = []

            if (
                "domain_controller_names" in tf_outputs
                and "domain_controller_private_ips" in tf_outputs
            ):
                dc_names = tf_outputs["domain_controller_names"]["value"]
                dc_ips = tf_outputs["domain_controller_private_ips"]["value"]
                if isinstance(dc_names, str):
                    dc_names = json.loads(dc_names)
                if isinstance(dc_ips, str):
                    dc_ips = json.loads(dc_ips)
                for i, (name, ip) in enumerate(zip(dc_names, dc_ips, strict=False)):
                    dc_vms.append({"name": name, "ip": ip, "index": i})

            primary_dc_ip = dc_vms[0]["ip"] if dc_vms else ""

            template_content = self._resolve_env_vars_in_template(
                template_content, primary_dc_ip
            )

            if (
                "workstation_names" in tf_outputs
                and "workstation_private_ips" in tf_outputs
            ):
                ws_names = tf_outputs["workstation_names"]["value"]
                ws_ips = tf_outputs["workstation_private_ips"]["value"]
                if isinstance(ws_names, str):
                    ws_names = json.loads(ws_names)
                if isinstance(ws_ips, str):
                    ws_ips = json.loads(ws_ips)
                for name, ip in zip(ws_names, ws_ips, strict=False):
                    workstation_vms.append({"name": name, "ip": ip})

            if "server_names" in tf_outputs and "server_private_ips" in tf_outputs:
                srv_names = tf_outputs["server_names"]["value"]
                srv_ips = tf_outputs["server_private_ips"]["value"]
                if isinstance(srv_names, str):
                    srv_names = json.loads(srv_names)
                if isinstance(srv_ips, str):
                    srv_ips = json.loads(srv_ips)
                for name, ip in zip(srv_names, srv_ips, strict=False):
                    server_vms.append({"name": name, "ip": ip})

            inventory_content = template_content

            if dc_vms:
                dc_hosts = ""
                primary_dc_host = ""
                additional_dc_hosts = ""

                for i, vm in enumerate(dc_vms):
                    host_entry = (
                        f"        {vm['name']}:\n          ansible_host: {vm['ip']}\n"
                    )
                    dc_hosts += host_entry

                    if i == 0:
                        primary_dc_host = host_entry
                    else:
                        additional_dc_hosts += host_entry

                inventory_content = inventory_content.replace(
                    "        # Dynamic DC hosts will be added here by the deployment system",
                    dc_hosts.rstrip(),
                )
                inventory_content = inventory_content.replace(
                    "        # First DC will be added here by the deployment system",
                    primary_dc_host.rstrip(),
                )
                inventory_content = inventory_content.replace(
                    "        # Additional DCs will be added here by the deployment system",
                    additional_dc_hosts.rstrip() if additional_dc_hosts else "        # No additional DCs",
                )

            if workstation_vms:
                ws_hosts = ""
                for vm in workstation_vms:
                    ws_hosts += (
                        f"        {vm['name']}:\n          ansible_host: {vm['ip']}\n"
                    )

                inventory_content = inventory_content.replace(
                    "        # Dynamic workstation hosts will be added here by the deployment system",
                    ws_hosts.rstrip(),
                )

            if server_vms:
                srv_hosts = ""
                for vm in server_vms:
                    srv_hosts += (
                        f"        {vm['name']}:\n          ansible_host: {vm['ip']}\n"
                    )

                inventory_content = inventory_content.replace(
                    "        # Dynamic server hosts will be added here by the deployment system",
                    srv_hosts.rstrip(),
                )

            return inventory_content

        except Exception as e:
            logger.error(f"Failed to generate dynamic inventory: {e}")
            raise

    def _resolve_env_vars_in_template(
        self, template_content: str, dc_private_ip: str = ""
    ) -> str:
        """Resolve environment variable lookups in the inventory template using config values."""
        try:
            import re

            # Get config values
            from ad_lab.core.config import Config

            config = Config()

            import json

            # Create a mapping of environment variable names to config values
            env_mapping = {
                "DOMAIN_ADMIN": config.admin_username,
                "DOMAIN_PASSWORD": config.admin_password,
                "DOMAIN_USER_PASSWORD": config.domain_user_password,
                "DOMAIN_NAME": config.domain_name,
                "DOMAIN_NETBIOS_NAME": config.domain_netbios_name,
                "DOMAIN_USERS_JSON": json.dumps(config.get_domain_users_list()),
                "ANSIBLE_WINRM_TRANSPORT": config.ansible_winrm_transport,
                "ANSIBLE_WINRM_PORT": str(config.ansible_winrm_port),
                "ANSIBLE_WINRM_SCHEME": config.ansible_winrm_scheme,
                "ANSIBLE_WINRM_OPERATION_TIMEOUT": str(
                    config.ansible_winrm_operation_timeout
                ),
                "ANSIBLE_WINRM_READ_TIMEOUT": str(config.ansible_winrm_read_timeout),
                "DC_PRIVATE_IP": dc_private_ip,
                "PRIMARY_DNS_SERVER": config.primary_dns_server,
                "SECONDARY_DNS_SERVER": config.secondary_dns_server,
            }

            # Pattern to match {{ lookup('env', 'VAR_NAME') | default('default_value') }}
            env_pattern = r"\{\{\s*lookup\('env',\s*'([^']+)'\)\s*\|\s*default\('([^']*)'\)\s*\}\}"

            def replace_env_lookup(match: re.Match[str]) -> str:
                var_name = match.group(1)
                default_value = match.group(2)
                value = env_mapping.get(var_name, default_value)
                return str(value) if value else default_value

            # Replace environment variable lookups
            template_content = re.sub(env_pattern, replace_env_lookup, template_content)

            # Pattern to match {{ lookup('env', 'VAR_NAME') }} or {{ lookup("env", "VAR_NAME") }} without default
            env_pattern_no_default = (
                r"\{\{\s*lookup\(['\"]env['\"]\s*,\s*['\"]([^'\"]+)['\"]\)\s*\}\}"
            )

            def replace_env_lookup_no_default(match: re.Match[str]) -> str:
                var_name = match.group(1)
                value = env_mapping.get(var_name, "")
                return str(value) if value else ""

            return re.sub(
                env_pattern_no_default, replace_env_lookup_no_default, template_content
            )

        except Exception as e:
            logger.error(f"Failed to resolve environment variables in template: {e}")
        return template_content

    def _dict_to_yaml(self, data: dict | list, indent: int = 0) -> str:
        """Simple YAML serializer fallback."""
        yaml_str = ""
        indent_str = "  " * indent

        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, dict | list):
                    yaml_str += (
                        f"{indent_str}{key}:\n{self._dict_to_yaml(value, indent + 1)}"
                    )
                else:
                    yaml_str += f"{indent_str}{key}: {value}\n"
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    yaml_str += f"{indent_str}-\n{self._dict_to_yaml(item, indent + 1)}"
                else:
                    yaml_str += f"{indent_str}- {item}\n"

        return yaml_str

    def _parse_vm_ips(self, outputs: dict[str, str], vm_type: str) -> list[str]:
        """Parse VM IPs from Terraform outputs."""
        import json

        plural_key = f"{vm_type}_private_ips"
        single_key = f"{vm_type}_private_ip"

        if plural_key in outputs:
            return json.loads(outputs[plural_key])
        elif single_key in outputs:
            return [outputs[single_key]]
        return []

    async def _test_single_vm(
        self, jumpbox_ip: str, vm_ip: str, vm_type: str
    ) -> tuple[str, bool]:
        """Test connectivity to a single VM."""
        ssh_cmd = f"ssh -o StrictHostKeyChecking=no azureuser@{jumpbox_ip} 'nc -z -w3 {vm_ip} 3389'"
        result = await asyncio.create_subprocess_shell(ssh_cmd)
        await result.communicate()
        return (f"{vm_type}:{vm_ip}", result.returncode == 0)

    async def _test_all_vms_parallel(
        self, jumpbox_ip: str, dc_ips: list[str], ws_ips: list[str], srv_ips: list[str]
    ) -> tuple[bool, list[str]]:
        """Test connectivity to all VMs in parallel."""
        tasks = []

        for dc_ip in dc_ips:
            tasks.append(self._test_single_vm(jumpbox_ip, dc_ip, "DC"))
        for ws_ip in ws_ips:
            tasks.append(self._test_single_vm(jumpbox_ip, ws_ip, "WS"))
        for srv_ip in srv_ips:
            tasks.append(self._test_single_vm(jumpbox_ip, srv_ip, "SRV"))

        results = await asyncio.gather(*tasks)
        all_accessible = all(result[1] for result in results)
        failed_vms = [result[0] for result in results if not result[1]]

        return all_accessible, failed_vms

    async def _test_connectivity(
        self, jumpbox_ip: str, outputs: dict[str, str]
    ) -> bool:
        """Test connectivity from jumpbox to Windows VMs."""
        try:
            dc_ips = self._parse_vm_ips(outputs, "domain_controller")
            ws_ips = self._parse_vm_ips(outputs, "workstation")
            srv_ips = self._parse_vm_ips(outputs, "server")

            if not dc_ips or not ws_ips:
                logger.error("No VM IPs found in outputs")
                return False

            self.console.print("Testing connectivity to Windows VMs...")

            total_vms = len(dc_ips) + len(ws_ips) + len(srv_ips)
            max_attempts = max(20, total_vms * 2)

            for attempt in range(max_attempts):
                self.console.print(
                    f"Attempt {attempt + 1}/{max_attempts}: Testing RDP connectivity..."
                )

                all_accessible, failed_vms = await self._test_all_vms_parallel(
                    jumpbox_ip, dc_ips, ws_ips, srv_ips
                )

                if not all_accessible:
                    logger.debug(f"VMs not accessible yet: {', '.join(failed_vms)}")

                if all_accessible:
                    logger.info(
                        f"Connectivity test passed - All {total_vms} VMs accessible "
                        f"({len(dc_ips)} DCs, {len(ws_ips)} workstations, {len(srv_ips)} servers)"
                    )
                    return True

                if attempt < max_attempts - 1:
                    self.console.print(
                        f"⏳ VMs not ready yet, waiting 10 seconds... "
                        f"(attempt {attempt + 1}/{max_attempts})"
                    )
                    await asyncio.sleep(10)

            logger.error(f"Failed to connect to all VMs after {max_attempts} attempts")
            return False

        except Exception as e:
            logger.error(f"Connectivity test failed: {e}")
            return False

    async def _deploy_domain_controller_from_jumpbox(self, jumpbox_ip: str) -> bool:
        """Deploy domain controller from jumpbox."""
        try:
            ssh_cmd = f"""ssh -o StrictHostKeyChecking=no azureuser@{jumpbox_ip} '
cd ~/ansible
export $(cat ansible.env | xargs)
export ANSIBLE_FORKS=20
ansible-playbook -i inventory.yml playbooks/deploy-domain-controller.yml --limit domain_controllers -e "ansible_winrm_server_cert_validation=ignore" --forks 20
'"""

            result = await asyncio.create_subprocess_shell(ssh_cmd)
            stdout, stderr = await result.communicate()

            if result.returncode != 0:
                error_msg = stderr.decode() if stderr else "Unknown error"
                logger.error(f"Domain controller deployment failed: {error_msg}")
                return False

            return True

        except Exception as e:
            logger.error(f"Domain controller deployment failed: {e}")
            return False

    async def _deploy_workstation_from_jumpbox(self, jumpbox_ip: str) -> bool:
        """Deploy workstation from jumpbox."""
        try:
            ssh_cmd = f"""ssh -o StrictHostKeyChecking=no azureuser@{jumpbox_ip} '
cd ~/ansible
export $(cat ansible.env | xargs)
export ANSIBLE_FORKS=20
ansible-playbook -i inventory.yml playbooks/deploy-workstation.yml --limit workstations -e "ansible_winrm_server_cert_validation=ignore" --forks 20
'"""

            result = await asyncio.create_subprocess_shell(ssh_cmd)
            stdout, stderr = await result.communicate()

            if result.returncode != 0:
                error_msg = stderr.decode() if stderr else "Unknown error"
                logger.error(f"Workstation deployment failed: {error_msg}")
                return False

            return True

        except Exception as e:
            logger.error(f"Workstation deployment failed: {e}")
            return False

    async def _has_servers(self, jumpbox_ip: str) -> bool:
        """Check if servers exist in the inventory."""
        try:
            ssh_cmd = f"""ssh -o StrictHostKeyChecking=no azureuser@{jumpbox_ip} '
cd ~/ansible
grep -q "servers:" inventory.yml && grep -A 10 "servers:" inventory.yml | grep -q "ansible_host"
'"""

            result = await asyncio.create_subprocess_shell(ssh_cmd)
            await result.communicate()

            return result.returncode == 0

        except Exception as e:
            logger.error(f"Failed to check for servers: {e}")
            return False

    async def _deploy_servers_from_jumpbox(self, jumpbox_ip: str) -> bool:
        """Deploy servers from jumpbox."""
        try:
            ssh_cmd = f"""ssh -o StrictHostKeyChecking=no azureuser@{jumpbox_ip} '
test -f ~/ansible/playbooks/deploy-servers.yml || test -f ~/ansible/playbooks/deploy.yml
'"""

            result = await asyncio.create_subprocess_shell(ssh_cmd)
            await result.communicate()

            playbook_name = (
                "deploy.yml"
                if result.returncode == 0
                else "deploy-servers.yml"
            )

            ssh_cmd = f"""ssh -o StrictHostKeyChecking=no azureuser@{jumpbox_ip} '
cd ~/ansible
export $(cat ansible.env | xargs)
export ANSIBLE_FORKS=20
ansible-playbook -i inventory.yml playbooks/{playbook_name} --limit servers -e "ansible_winrm_server_cert_validation=ignore" --forks 20
'"""

            result = await asyncio.create_subprocess_shell(ssh_cmd)
            stdout, stderr = await result.communicate()

            if result.returncode != 0:
                error_msg = stderr.decode() if stderr else "Unknown error"
                logger.error(f"Server deployment failed: {error_msg}")
                return False

            return True

        except Exception as e:
            logger.error(f"Server deployment failed: {e}")
            return False
