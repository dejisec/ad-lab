"""Azure cloud management."""

import asyncio
import subprocess

from loguru import logger
from rich.console import Console

from .config import Config


class AzureManager:
    """Manages Azure cloud operations."""

    def __init__(self, config: Config, console: Console):
        self.config = config
        self.console = console

    async def check_authentication(self) -> bool:
        """Check if Azure CLI is authenticated."""
        try:
            logger.info("Checking Azure authentication...")
            result = await self._run_azure_command(["account", "show"])
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Azure authentication check failed: {e}")
            return False

    async def get_subscription_info(self) -> dict[str, str] | None:
        """Get current Azure subscription information."""
        try:
            result = await self._run_azure_command(
                ["account", "show", "--query", "{name:name,id:id,user:user.name}"]
            )
            if result.returncode == 0:
                import json

                stdout = result.stdout
                stdout_str = (
                    stdout.decode("utf-8") if isinstance(stdout, bytes) else stdout
                )
                return json.loads(stdout_str)  # type: ignore[no-any-return]
            return None
        except Exception as e:
            logger.error(f"Failed to get subscription info: {e}")
            return None

    async def check_resource_group_exists(self) -> bool:
        """Check if the resource group exists."""
        try:
            result = await self._run_azure_command(
                ["group", "exists", "--name", self.config.resource_group_name]
            )
            stdout = result.stdout
            stdout_str = stdout.decode("utf-8") if isinstance(stdout, bytes) else stdout
            return result.returncode == 0 and "true" in stdout_str.lower()
        except Exception as e:
            logger.error(f"Failed to check resource group: {e}")
            return False

    async def create_resource_group(self) -> bool:
        """Create the Azure resource group."""
        try:
            logger.info(f"Creating resource group: {self.config.resource_group_name}")
            result = await self._run_azure_command(
                [
                    "group",
                    "create",
                    "--name",
                    self.config.resource_group_name,
                    "--location",
                    self.config.location,
                    "--tags",
                    "Environment=Lab Project=AD-Lab",
                ]
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Failed to create resource group: {e}")
            return False

    async def delete_resource_group(self) -> bool:
        """Delete the Azure resource group."""
        try:
            logger.info(f"Deleting resource group: {self.config.resource_group_name}")
            result = await self._run_azure_command(
                [
                    "group",
                    "delete",
                    "--name",
                    self.config.resource_group_name,
                    "--yes",
                    "--no-wait",
                ]
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Failed to delete resource group: {e}")
            return False

    async def list_vms(self) -> list[dict[str, str]]:
        """List VMs in the resource group."""
        try:
            result = await self._run_azure_command(
                [
                    "vm",
                    "list",
                    "--resource-group",
                    self.config.resource_group_name,
                    "--query",
                    "[].{name:name,powerState:powerState,privateIP:privateIps,publicIP:publicIps}",
                    "--output",
                    "table",
                ]
            )

            if result.returncode == 0:
                # Parse table output
                stdout = result.stdout
                stdout_str = (
                    stdout.decode("utf-8") if isinstance(stdout, bytes) else stdout
                )
                lines = stdout_str.strip().split("\n")
                vms = []
                for line in lines[2:]:  # Skip header
                    if line.strip():
                        parts = line.split()
                        if len(parts) >= 4:
                            vms.append(
                                {
                                    "name": parts[0],
                                    "power_state": parts[1],
                                    "private_ip": parts[2],
                                    "public_ip": parts[3],
                                }
                            )
                return vms
            return []
        except Exception as e:
            logger.error(f"Failed to list VMs: {e}")
            return []

    async def _run_azure_command(self, args: list[str]) -> subprocess.CompletedProcess:
        """Run Azure CLI command."""
        cmd = ["az"] + args

        process = await asyncio.create_subprocess_exec(
            *cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )

        stdout, stderr = await process.communicate()

        return subprocess.CompletedProcess(
            args=cmd,
            returncode=process.returncode or 0,
            stdout=stdout if stdout is not None else b"",
            stderr=stderr if stderr is not None else b"",
        )

    def validate_prerequisites(self) -> list[str]:
        """Validate Azure prerequisites."""
        errors = []

        # Check if Azure CLI is installed
        try:
            result = subprocess.run(
                ["az", "--version"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            if result.returncode != 0:
                errors.append("Azure CLI is not installed or not working")
        except (subprocess.TimeoutExpired, FileNotFoundError):
            errors.append("Azure CLI is not installed")

        # Check if logged in
        try:
            result = subprocess.run(
                ["az", "account", "show"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            if result.returncode != 0:
                errors.append("Not logged into Azure. Run 'az login' first")
        except (subprocess.TimeoutExpired, FileNotFoundError):
            errors.append("Azure CLI authentication failed")

        return errors
