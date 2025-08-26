"""Ansible configuration management."""

import asyncio
import os
import subprocess
from pathlib import Path

from loguru import logger
from rich.console import Console

from .config import Config


class AnsibleManager:
    """Manages Ansible playbook execution."""

    def __init__(self, config: Config, console: Console):
        self.config = config
        self.console = console
        self.ansible_dir = config.ansible_dir
        self.inventory_file = config.inventory_file

    async def deploy_domain_controller(self, outputs: dict[str, str]) -> bool:
        """Deploy domain controller using Ansible."""
        try:
            logger.info("Deploying domain controller...")

            env = self._create_ansible_env(outputs)

            playbook = self.ansible_dir / "playbooks" / "deploy-domain-controller.yml"
            result = await self._run_ansible_playbook(
                playbook, env=env, limit="domain_controllers"
            )

            return result.returncode == 0
        except Exception as e:
            logger.error(f"Domain controller deployment failed: {e}")
            return False

    async def deploy_workstation(self, outputs: dict[str, str]) -> bool:
        """Deploy workstation using Ansible."""
        try:
            logger.info("Deploying workstation...")

            env = self._create_ansible_env(outputs)

            playbook = self.ansible_dir / "playbooks" / "deploy-workstation.yml"
            result = await self._run_ansible_playbook(
                playbook, env=env, limit="workstations"
            )

            return result.returncode == 0
        except Exception as e:
            logger.error(f"Workstation deployment failed: {e}")
            return False

    async def deploy_all(self, outputs: dict[str, str]) -> bool:
        """Deploy all components using Ansible."""
        try:
            logger.info("Deploying all components...")

            env = self._create_ansible_env(outputs)

            playbook = self.ansible_dir / "playbooks" / "deploy.yml"
            result = await self._run_ansible_playbook(playbook, env=env)

            return result.returncode == 0
        except Exception as e:
            logger.error(f"Full deployment failed: {e}")
            return False

    def _create_ansible_env(self, outputs: dict[str, str]) -> dict[str, str]:
        """Create environment variables for Ansible."""
        env = {
            "DC_PRIVATE_IP": outputs.get("domain_controller_private_ip", ""),
            "WORKSTATION_PRIVATE_IP": outputs.get("workstation_private_ip", ""),
            "ADMIN_USERNAME": outputs.get("admin_username", ""),
            "ADMIN_PASSWORD": self.config.admin_password,
            "DOMAIN_NAME": outputs.get("domain_name", ""),
            "DOMAIN_NETBIOS_NAME": outputs.get("domain_netbios_name", ""),
        }

        env.update(dict(os.environ))

        return env

    async def _run_ansible_playbook(
        self, playbook: Path, env: dict[str, str], limit: str | None = None
    ) -> subprocess.CompletedProcess:
        """Run Ansible playbook."""
        cmd = ["ansible-playbook", "-i", str(self.inventory_file), str(playbook)]

        if limit:
            cmd.extend(["--limit", limit])

        process = await asyncio.create_subprocess_exec(
            *cmd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        stdout, stderr = await process.communicate()

        stdout_bytes = stdout if stdout is not None else b""
        stderr_bytes = stderr if stderr is not None else b""

        return subprocess.CompletedProcess(
            args=cmd,
            returncode=process.returncode or 0,
            stdout=stdout_bytes,
            stderr=stderr_bytes,
        )

    def validate_configuration(self) -> list[str]:
        """Validate Ansible configuration."""
        errors = []

        if not self.ansible_dir.exists():
            errors.append(f"Ansible directory not found: {self.ansible_dir}")
            return errors

        required_playbooks = [
            "playbooks/deploy.yml",
            "playbooks/deploy-domain-controller.yml",
            "playbooks/deploy-workstation.yml",
        ]

        for playbook in required_playbooks:
            playbook_path = self.ansible_dir / playbook
            if not playbook_path.exists():
                errors.append(f"Missing Ansible playbook: {playbook}")

        required_roles = [
            "playbooks/roles/domain-controller/tasks/main.yml",
            "playbooks/roles/workstation/tasks/main.yml",
        ]

        for role in required_roles:
            role_path = self.ansible_dir / role
            if not role_path.exists():
                errors.append(f"Missing Ansible role: {role}")

        if not self.inventory_file.exists():
            errors.append(f"Ansible inventory file not found: {self.inventory_file}")

        return errors
