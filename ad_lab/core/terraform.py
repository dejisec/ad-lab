"""Terraform infrastructure management."""

import asyncio
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from loguru import logger
from rich.console import Console
from rich.panel import Panel

from .config import Config


class TerraformManager:
    """Manages Terraform infrastructure deployment."""

    def __init__(self, config: Config, console: Console):
        self.config = config
        self.console = console
        self.terraform_dir = config.terraform_dir

    async def init(self) -> bool:
        """Initialize Terraform workspace."""
        try:
            logger.info("Initializing Terraform...")

            await self._ensure_tfvars_exists()

            result = await self._run_terraform_command(["init"])
            if result.returncode != 0:
                logger.error("Terraform init failed!")
                self._display_terraform_error("init", result.stderr, result.stdout)
                return False

            logger.info("Terraform init completed successfully")
            return True
        except Exception as e:
            logger.error(f"Terraform init failed with exception: {e}")
            return False

    async def plan(self) -> tuple[bool, str]:
        """Create Terraform plan."""
        try:
            logger.info("Creating Terraform plan...")
            result = await self._run_terraform_command(["plan", "-parallelism=20"])
            if result.returncode != 0:
                logger.error("Terraform plan failed!")
                self._display_terraform_error("plan", result.stderr, result.stdout)
                return False, result.stderr or result.stdout
            return True, result.stdout
        except Exception as e:
            logger.error(f"Terraform plan failed with exception: {e}")
            return False, str(e)

    async def apply(self, auto_approve: bool = True) -> bool:
        """Apply Terraform configuration with automatic recovery for known issues."""
        try:
            logger.info("Applying Terraform configuration...")
            cmd = ["apply", "-parallelism=20"]
            if auto_approve:
                cmd.append("-auto-approve")

            result = await self._run_terraform_command(cmd)
            if result.returncode != 0:
                # Check for VM extension polling error
                polling_error = b"polling after CreateOrUpdate: internal-error: "
                polling_error += b"unimplemented polling status"
                if polling_error in result.stderr:
                    logger.warning(
                        "Detected VM extension polling error - attempting recovery..."
                    )
                    if await self._recover_from_extension_polling_error():
                        logger.info("Recovery successful - retrying apply...")
                        # Retry the apply
                        result = await self._run_terraform_command(cmd)
                        if result.returncode == 0:
                            logger.info(
                                "Terraform apply completed successfully after recovery"
                            )
                            return True
                logger.error("Terraform apply failed!")
                self._display_terraform_error("apply", result.stderr, result.stdout)
                return False

            logger.info("Terraform apply completed successfully")
            return True
        except Exception as e:
            logger.error(f"Terraform apply failed with exception: {e}")
            return False

    async def destroy(self, auto_approve: bool = True) -> bool:
        """Destroy Terraform infrastructure and clean up generated files."""
        try:
            logger.info("Destroying Terraform infrastructure...")
            cmd = ["destroy", "-parallelism=20"]
            if auto_approve:
                cmd.append("-auto-approve")

            result = await self._run_terraform_command(cmd)
            if result.returncode != 0:
                logger.error("Terraform destroy failed!")
                self._display_terraform_error("destroy", result.stderr, result.stdout)
                return False

            logger.info("Terraform destroy completed successfully")

            self._cleanup_generated_files()

            return True
        except Exception as e:
            logger.error(f"Terraform destroy failed with exception: {e}")
            return False

    def _cleanup_generated_files(self) -> None:
        """Clean up files generated during deployment."""
        logger.info("Cleaning up deployment-generated files...")

        cleanup_files = [
            self.terraform_dir / "terraform.tfvars",
            self.terraform_dir / "terraform.tfstate",
            self.terraform_dir / "terraform.tfstate.backup",
            self.terraform_dir / ".terraform.lock.hcl",
            Path("ansible/jumpbox-inventory.yml"),
            Path("ansible/setup-jumpbox.yml"),
            Path("ansible/ansible.env"),
        ]

        for file_path in cleanup_files:
            if file_path.exists():
                try:
                    file_path.unlink()
                    logger.debug(f"Removed: {file_path}")
                except Exception as e:
                    logger.warning(f"Failed to remove {file_path}: {e}")

        cleanup_dirs = [
            self.terraform_dir / ".terraform",
        ]

        for dir_path in cleanup_dirs:
            if dir_path.exists():
                try:
                    shutil.rmtree(dir_path)
                    logger.debug(f"Removed directory: {dir_path}")
                except Exception as e:
                    logger.warning(f"Failed to remove directory {dir_path}: {e}")

        logger.info("Cleanup completed")

    async def output(self, name: str) -> str | None:
        """Get Terraform output value."""
        try:
            result = await self._run_terraform_command(["output", "-raw", name])
            if result.returncode == 0:
                stdout = result.stdout
                if isinstance(stdout, bytes):
                    stdout_str = stdout.decode("utf-8")
                    return stdout_str.strip()
                elif isinstance(stdout, str):
                    return stdout.strip()

            result = await self._run_terraform_command(["output", "-json", name])
            if result.returncode == 0:
                stdout = result.stdout
                if isinstance(stdout, bytes):
                    stdout_str = stdout.decode("utf-8")
                    return stdout_str.strip()
                elif isinstance(stdout, str):
                    return stdout.strip()

            return None
        except Exception as e:
            logger.error(f"Failed to get Terraform output {name}: {e}")
            return None

    async def get_all_outputs(self) -> dict[str, str]:
        """Get all Terraform outputs."""
        outputs = {}
        expected_outputs = [
            "jumpbox_public_ip",
            "admin_username",
            "domain_name",
            "domain_netbios_name",
            "domain_controller_names",
            "domain_controller_private_ips",
            "workstation_names",
            "workstation_private_ips",
            "server_names",
            "server_private_ips",
            "server_roles",
        ]

        for output_name in expected_outputs:
            value = await self.output(output_name)
            if value:
                outputs[output_name] = value

        if "domain_controller_private_ips" in outputs:
            import json

            try:
                dc_ips = json.loads(outputs["domain_controller_private_ips"])
                if dc_ips and len(dc_ips) > 0:
                    outputs["domain_controller_private_ip"] = dc_ips[0]
            except json.JSONDecodeError:
                logger.warning("Failed to parse domain_controller_private_ips JSON")

        if "workstation_private_ips" in outputs:
            import json

            try:
                ws_ips = json.loads(outputs["workstation_private_ips"])
                if ws_ips and len(ws_ips) > 0:
                    outputs["workstation_private_ip"] = ws_ips[0]
            except json.JSONDecodeError:
                logger.warning("Failed to parse workstation_private_ips JSON")

        return outputs

    async def _ensure_tfvars_exists(self) -> None:
        """Ensure terraform.tfvars exists and is up to date."""
        tfvars_path = self.terraform_dir / "terraform.tfvars"

        if not tfvars_path.exists():
            logger.info("Creating terraform.tfvars from configuration...")
            self.config.create_terraform_tfvars(tfvars_path)
        else:
            logger.info("terraform.tfvars exists, using existing configuration")

    async def _run_terraform_command(
        self, args: list[str]
    ) -> subprocess.CompletedProcess:
        """Run Terraform command with proper environment."""
        cmd = ["terraform"] + args

        env = {
            "TF_VAR_admin_password": self.config.admin_password,
            "TF_VAR_domain_name": self.config.domain_name,
            "TF_VAR_domain_netbios_name": self.config.domain_netbios_name,
            "TF_VAR_location": self.config.location,
            "TF_VAR_resource_group_name": self.config.resource_group_name,
            "TF_VAR_vnet_address_space": self.config.vnet_address_space,
            "TF_VAR_dc_subnet_prefix": self.config.dc_subnet_prefix,
            "TF_VAR_workstation_subnet_prefix": self.config.workstation_subnet_prefix,
            "TF_VAR_jumpbox_subnet_prefix": self.config.jumpbox_subnet_prefix,
            "TF_VAR_dc_private_ip": self.config.dc_private_ip,
            "TF_VAR_workstation_private_ip": self.config.workstation_private_ip,
            "TF_VAR_source_ssh_ip": self.config.source_ssh_ip,
        }

        env.update(dict(os.environ))

        process = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=self.terraform_dir,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        stdout, stderr = await process.communicate()

        # Handle None cases and convert to bytes for CompletedProcess
        stdout_bytes = stdout if stdout is not None else b""
        stderr_bytes = stderr if stderr is not None else b""

        return subprocess.CompletedProcess(
            args=cmd,
            returncode=process.returncode or 0,
            stdout=stdout_bytes,
            stderr=stderr_bytes,
        )

    async def _recover_from_extension_polling_error(self) -> bool:
        """Recover from VM extension polling errors."""
        try:
            logger.info("Checking actual VM extension status in Azure...")

            rg_cmd = ["output", "-raw", "resource_group_name"]
            rg_result = await self._run_terraform_command(rg_cmd)
            if rg_result.returncode != 0:
                logger.warning("Could not get resource group from Terraform output")
                return False
            resource_group = rg_result.stdout.decode().strip()

            azure_check = await asyncio.create_subprocess_exec(
                "az",
                "vm",
                "extension",
                "list",
                "--resource-group",
                resource_group,
                "--output",
                "json",
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            stdout, _ = await azure_check.communicate()

            if azure_check.returncode != 0:
                logger.warning("No successful extensions found in Azure")
                return False

            extensions = json.loads(stdout.decode())
            successful_extensions = []

            for ext in extensions:
                if ext.get("provisioningState") == "Succeeded":
                    vm_name = ext["id"].split("/")[-3]
                    ext_name = ext["name"]
                    logger.info(
                        f"Found deployed extension: {ext_name} on VM: {vm_name}"
                    )
                    successful_extensions.append((vm_name, ext_name, ext["id"]))

            if not successful_extensions:
                logger.warning("No successful extensions found")
                return False

            return await self._import_missing_extensions(successful_extensions)

        except Exception as e:
            logger.error(f"Recovery failed: {e}")
            return False

    async def _import_missing_extensions(
        self, successful_extensions: list[tuple[str, str, str]]
    ) -> bool:
        """Import missing VM extensions into Terraform state."""
        logger.info("Extensions deployed in Azure. Refreshing Terraform state...")

        refresh_result = await self._run_terraform_command(["refresh"])
        if refresh_result.returncode != 0:
            return False

        logger.info("State refresh successful")

        state_result = await self._run_terraform_command(["state", "list"])
        if state_result.returncode != 0:
            return True

        state_resources = state_result.stdout.decode().splitlines()

        for vm_name, ext_name, ext_id in successful_extensions:
            resource_addr = self._get_extension_resource_address(vm_name, ext_name)
            if not resource_addr:
                continue

            if resource_addr not in state_resources:
                logger.info(f"Importing missing extension: {resource_addr}")
                import_cmd = ["import", resource_addr, ext_id]
                import_result = await self._run_terraform_command(import_cmd)
                if import_result.returncode == 0:
                    logger.info(f"Successfully imported {resource_addr}")
                else:
                    logger.warning(f"Failed to import {resource_addr}")

        return True

    def _get_extension_resource_address(
        self, vm_name: str, ext_name: str
    ) -> str | None:
        """Get Terraform resource address for VM extension."""
        if "DC" in vm_name.upper():
            match = re.search(r"dc(\d+)", ext_name, re.IGNORECASE)
            if match:
                index = int(match.group(1)) - 1
                return f"azurerm_virtual_machine_extension." f"dc_winrm_config[{index}]"
        elif "PC" in vm_name.upper():
            match = re.search(r"wks(\d+)", ext_name, re.IGNORECASE)
            if match:
                index = int(match.group(1)) - 1
                return (
                    f"azurerm_virtual_machine_extension."
                    f"workstation_winrm_config[{index}]"
                )
        return None

    def _display_terraform_error(self, command: str, stderr: str, stdout: str) -> None:
        """Display Terraform error in a user-friendly format."""

        error_content = []

        if stderr:
            error_content.append(f"[bold red]Error Output:[/bold red]\n{stderr}")

        if stdout and stdout.strip():
            error_content.append(
                f"[bold yellow]Command Output:[/bold yellow]\n{stdout}"
            )

        if error_content:
            self.console.print(
                Panel(
                    "\n\n".join(error_content),
                    title=f"Terraform {command.title()} Failed",
                    style="bold red",
                    expand=False,
                )
            )
        else:
            self.console.print(
                Panel.fit(
                    f"Terraform {command} failed with no output. Check your configuration.",
                    style="bold red",
                )
            )

    def validate_configuration(self) -> list[str]:
        """Validate Terraform configuration."""
        errors = []

        required_files = ["main.tf", "variables.tf", "outputs.tf"]
        for file_name in required_files:
            if not (self.terraform_dir / file_name).exists():
                errors.append(f"Missing required Terraform file: {file_name}")

        return errors
