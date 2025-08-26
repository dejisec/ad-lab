"""Main deployment orchestrator."""

import typing

from loguru import logger
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .ansible import AnsibleManager
from .azure import AzureManager
from .config import Config
from .jumpbox_manager import JumpboxManager
from .terraform import TerraformManager


class DeploymentManager:
    """Orchestrates the complete AD Lab deployment."""

    def __init__(self, config: Config):
        self.config = config
        self.console = Console()
        self.terraform = TerraformManager(config, self.console)
        self.ansible = AnsibleManager(config, self.console)
        self.azure = AzureManager(config, self.console)
        self.jumpbox = JumpboxManager(config, self.console)

    async def deploy(self, auto_approve: bool = True) -> bool:
        """Deploy the complete AD Lab."""
        try:
            self.console.print(
                Panel.fit("Starting AD Lab Deployment", style="bold blue")
            )

            if not await self._validate_prerequisites():
                return False

            if not await self._deploy_infrastructure(auto_approve):
                return False

            outputs = await self.terraform.get_all_outputs()
            if not outputs:
                logger.error("Failed to get Terraform outputs")
                return False

            if not await self._deploy_configuration(outputs):
                return False

            self._display_deployment_results(outputs)

            return True

        except Exception as e:
            logger.error(f"Deployment failed: {e}")
            return False

    async def destroy(self, auto_approve: bool = True) -> bool:
        """Destroy the AD Lab infrastructure."""
        try:
            self.console.print(Panel.fit("Destroying AD Lab", style="bold red"))

            if not await self._validate_prerequisites():
                return False

            self.console.print("Destroying Terraform-managed resources...")
            if not await self.terraform.destroy(auto_approve):
                logger.error("Terraform destroy failed")
                return False

            self.console.print("Performing additional cleanup...")
            cleanup_success = await self._cleanup_orphaned_resources()
            if not cleanup_success:
                logger.warning("Some orphaned resources may remain")

            self.console.print("Verifying resource cleanup...")
            verification_success = await self._verify_destruction()

            if verification_success:
                self.console.print(
                    Panel.fit("AD Lab destroyed successfully", style="bold green")
                )
            else:
                self.console.print(
                    Panel.fit(
                        "Destruction completed with warnings", style="bold yellow"
                    )
                )
            return True

        except Exception as e:
            logger.error(f"Destruction failed: {e}")
            return False

    async def _cleanup_orphaned_resources(self) -> bool:
        """Clean up any resources that might not be handled by Terraform."""
        try:
            logger.info("Checking for orphaned resources...")

            rg_exists = await self.azure.check_resource_group_exists()
            if rg_exists:
                vms = await self.azure.list_vms()
                if vms:
                    logger.warning(
                        f"Found {len(vms)} VMs still running after Terraform destroy"
                    )
                    return False
                else:
                    logger.info("No VMs found - cleanup appears successful")

            return True

        except Exception as e:
            logger.error(f"Orphaned resource cleanup failed: {e}")
            return False

    async def _verify_destruction(self) -> bool:
        """Verify that all resources have been properly destroyed."""
        try:
            rg_exists = await self.azure.check_resource_group_exists()

            if not rg_exists:
                logger.info("Resource group deleted - complete cleanup verified")
                return True

            vms = await self.azure.list_vms()
            if vms:
                logger.warning(f"Resource group exists with {len(vms)} VMs remaining")
                return False

            logger.info("Resource group exists but appears empty")
            return True

        except Exception as e:
            logger.error(f"Destruction verification failed: {e}")
            return False

    async def status(self) -> dict[str, typing.Any]:
        """Get deployment status."""
        try:
            status = {
                "azure_authenticated": await self.azure.check_authentication(),
                "resource_group_exists": await self.azure.check_resource_group_exists(),
                "terraform_initialized": await self._check_terraform_state(),
                "vms": await self.azure.list_vms(),
            }

            outputs = await self.terraform.get_all_outputs()
            if outputs:
                status["terraform_outputs"] = outputs

            return status

        except Exception as e:
            logger.error(f"Status check failed: {e}")
            return {"error": str(e)}

    async def _validate_prerequisites(self) -> bool:
        """Validate all prerequisites."""
        self.console.print("Validating prerequisites...")

        errors = []

        azure_errors = self.azure.validate_prerequisites()
        errors.extend(azure_errors)

        terraform_errors = self.terraform.validate_configuration()
        errors.extend(terraform_errors)

        ansible_errors = self.ansible.validate_configuration()
        errors.extend(ansible_errors)

        if errors:
            self.console.print(
                Panel.fit(
                    "\n".join(f"{error}" for error in errors),
                    title="Validation Errors",
                    style="bold red",
                )
            )
            return False

        self.console.print("Prerequisites validated", style="bold green")
        return True

    async def _deploy_infrastructure(self, auto_approve: bool) -> bool:
        """Deploy infrastructure using Terraform."""
        self.console.print("Deploying infrastructure...")

        if not await self.terraform.init():
            return False

        success, plan_output = await self.terraform.plan()
        if not success:
            return False

        if not auto_approve:
            self.console.print(Panel(plan_output, title="Terraform Plan"))
            if (
                not self.console.input("Continue with deployment? (y/N): ")
                .lower()
                .startswith("y")
            ):
                return False

        if not await self.terraform.apply(auto_approve):
            return False

        self.console.print("Infrastructure deployed", style="bold green")
        return True

    async def _deploy_configuration(self, outputs: dict[str, str]) -> bool:
        """Deploy configuration using jumpbox-based Ansible."""
        self.console.print("Deploying configuration via jumpbox...")

        jumpbox_ip = outputs.get("jumpbox_public_ip")
        if not jumpbox_ip:
            logger.error("No jumpbox IP found in outputs")
            return False

        if not await self.jumpbox.setup_jumpbox(jumpbox_ip, outputs):
            return False

        if not await self.jumpbox.deploy_from_jumpbox(jumpbox_ip, outputs):
            return False

        self.console.print("Configuration deployed", style="bold green")
        return True

    async def _check_terraform_state(self) -> bool:
        """Check if Terraform state exists."""
        state_file = self.config.terraform_dir / "terraform.tfstate"
        return state_file.exists()

    def _add_vm_ips_to_table(
        self, table: Table, outputs: dict[str, str], key: str, label: str
    ) -> None:
        """Add VM IPs to the deployment results table."""
        import json

        if f"{key}_private_ips" in outputs:
            try:
                ips = json.loads(outputs[f"{key}_private_ips"])
                if ips:  # Only show if VMs exist
                    ips_str = ", ".join(ips) if len(ips) > 1 else ips[0]
                    table.add_row(label, ips_str)
            except json.JSONDecodeError:
                # Fallback to single IP
                single_ip = outputs.get(f"{key}_private_ip", "N/A")
                if single_ip != "N/A":
                    table.add_row(label.rstrip("s"), single_ip)
        else:
            # Try single IP format
            single_ip = outputs.get(f"{key}_private_ip", "N/A")
            if single_ip != "N/A":
                table.add_row(label.rstrip("s"), single_ip)

    def _display_deployment_results(self, outputs: dict[str, str]) -> None:
        """Display deployment results."""
        table = Table(title="AD Lab Deployment Complete")
        table.add_column("Component", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Jumpbox IP", outputs.get("jumpbox_public_ip", "N/A"))
        self._add_vm_ips_to_table(
            table, outputs, "domain_controller", "Domain Controllers"
        )
        self._add_vm_ips_to_table(table, outputs, "workstation", "Workstations")
        self._add_vm_ips_to_table(table, outputs, "server", "Servers")
        table.add_row("Domain", outputs.get("domain_name", "N/A"))
        table.add_row("Admin Username", outputs.get("admin_username", "N/A"))

        self.console.print(table)

        # Reuse the helper function from cli.py
        from ad_lab.cli import _build_connection_instructions

        instructions = _build_connection_instructions(outputs)

        self.console.print(
            Panel(instructions, title="Connection Information", style="bold blue")
        )
