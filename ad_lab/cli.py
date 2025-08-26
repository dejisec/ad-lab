"""Command-line interface for AD Lab."""

import asyncio
import sys
from pathlib import Path

import click
from loguru import logger
from rich.console import Console
from rich.panel import Panel

from .core.config import Config
from .core.deployment import DeploymentManager


def setup_logging(log_level: str, log_file: Path | None = None) -> None:
    """Setup logging configuration."""
    # Remove default handler
    logger.remove()

    # Add console handler
    logger.add(
        sys.stderr,
        level=log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    )

    # Add file handler if specified
    if log_file:
        logger.add(
            log_file,
            level=log_level,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
            rotation="10 MB",
            retention="7 days",
        )


@click.group()
@click.option(
    "--config-file", "-c", type=click.Path(exists=True), help="Configuration file path"
)
@click.option("--log-level", "-l", default="INFO", help="Logging level")
@click.option("--log-file", "-f", type=click.Path(), help="Log file path")
@click.pass_context
def cli(
    ctx: click.Context,
    config_file: str | None,  # noqa: ARG001
    log_level: str,
    log_file: str | None,  # noqa: ARG001
) -> None:
    """Azure Active Directory Lab for Security Testing."""
    # Setup logging
    log_file_path = Path(log_file) if log_file else None
    setup_logging(log_level, log_file_path)

    # Load configuration
    config = Config()

    ctx.obj = {"config": config, "console": Console()}


@cli.command()
@click.option("--auto-approve", "-y", is_flag=True, help="Skip confirmation prompts")
@click.pass_context
def deploy(ctx: click.Context, auto_approve: bool) -> None:
    """Deploy the AD Lab infrastructure and configuration."""
    config = ctx.obj["config"]
    console = ctx.obj["console"]

    async def run_deployment() -> None:
        manager = DeploymentManager(config)
        success = await manager.deploy(auto_approve=auto_approve)

        if success:
            console.print(
                Panel.fit("Deployment completed successfully!", style="bold green")
            )
        else:
            console.print(Panel.fit("Deployment failed!", style="bold red"))
            sys.exit(1)

    asyncio.run(run_deployment())


@cli.command()
@click.option("--auto-approve", "-y", is_flag=True, help="Skip confirmation prompts")
@click.pass_context
def destroy(ctx: click.Context, auto_approve: bool) -> None:
    """Destroy the AD Lab infrastructure."""
    config = ctx.obj["config"]
    console = ctx.obj["console"]

    # Confirm destruction
    if not auto_approve:
        console.print(
            Panel.fit(
                "This will destroy the entire AD Lab infrastructure!\n"
                "This action cannot be undone.",
                style="bold red",
            )
        )

        if not click.confirm("Are you sure you want to continue?"):
            console.print("Operation cancelled.")
            return

        console.print("\n[bold red]Final confirmation required:[/bold red]")
        confirmation = click.prompt("Type 'DESTROY' (all caps) to confirm", type=str)
        if confirmation != "DESTROY":
            console.print(
                f"Expected 'DESTROY', got '{confirmation}'. Operation cancelled."
            )
            return

    async def run_destruction() -> None:
        manager = DeploymentManager(config)
        success = await manager.destroy(auto_approve=auto_approve)

        if success:
            console.print(
                Panel.fit("Infrastructure destroyed successfully!", style="bold green")
            )
        else:
            console.print(Panel.fit("Destruction failed!", style="bold red"))
            sys.exit(1)

    asyncio.run(run_destruction())


@cli.command()
@click.pass_context
def status(ctx: click.Context) -> None:
    """Show deployment status."""
    config = ctx.obj["config"]
    console = ctx.obj["console"]

    async def run_status() -> None:
        manager = DeploymentManager(config)
        status_info = await manager.status()

        # Display status
        console.print(Panel.fit("📊 Deployment Status", style="bold blue"))

        for key, value in status_info.items():
            if key == "vms" and isinstance(value, list):
                console.print(f"VMs: {len(value)} found")
                for vm in value:
                    if isinstance(vm, dict):
                        console.print(
                            f"  - {vm.get('name', 'Unknown')}: {vm.get('power_state', 'Unknown')}"
                        )
            elif key == "terraform_outputs" and isinstance(value, dict):
                console.print("Terraform Outputs:")
                for output_key, output_value in value.items():
                    console.print(f"  - {output_key}: {output_value}")
            else:
                console.print(f"{key}: {value}")

    asyncio.run(run_status())


@cli.command()
@click.pass_context
def validate(ctx: click.Context) -> None:
    """Validate configuration and prerequisites."""
    config = ctx.obj["config"]
    console = ctx.obj["console"]

    async def run_validation() -> None:
        manager = DeploymentManager(config)
        success = await manager._validate_prerequisites()

        if success:
            console.print(Panel.fit("All validations passed!", style="bold green"))
        else:
            console.print(Panel.fit("Validation failed!", style="bold red"))
            sys.exit(1)

    asyncio.run(run_validation())


def _format_vm_connections(
    vm_ips: list[str],
    vm_names: list[str],
    jumpbox_ip: str,
    base_port: int,
    section_title: str,
) -> str:
    """Format VM connection instructions."""
    instructions = f"{section_title}:\n"
    for i, (ip, name) in enumerate(zip(vm_ips, vm_names, strict=False)):
        port = base_port + i
        instructions += f"   {name}:\n"
        instructions += f"   ssh -L {port}:{ip}:3389 azureuser@{jumpbox_ip}\n"
        instructions += f"   Then RDP to: localhost:{port}\n\n"
    return instructions


def _build_connection_instructions(outputs: dict[str, str]) -> str:
    """Build connection instructions from Terraform outputs."""
    import json

    jumpbox_ip = outputs.get("jumpbox_public_ip", "N/A")
    admin_username = outputs.get("admin_username", "N/A")
    domain_name = outputs.get("domain_name", "N/A")

    instructions = f"""Connection Instructions:

1. SSH to Jumpbox:
   ssh azureuser@{jumpbox_ip}\n"""

    # Domain Controllers
    instructions += "\n"
    if "domain_controller_private_ips" in outputs:
        try:
            dc_ips = json.loads(outputs["domain_controller_private_ips"])
            dc_names = json.loads(outputs.get("domain_controller_names", "[]"))
            instructions += _format_vm_connections(
                dc_ips, dc_names, jumpbox_ip, 3389, "2. Domain Controller RDP"
            )
        except json.JSONDecodeError:
            dc_ip = outputs.get("domain_controller_private_ip", "N/A")
            instructions += "2. Domain Controller RDP:\n"
            instructions += f"   ssh -L 3389:{dc_ip}:3389 azureuser@{jumpbox_ip}\n"
            instructions += "   Then RDP to: localhost:3389\n\n"
    else:
        dc_ip = outputs.get("domain_controller_private_ip", "N/A")
        instructions += "2. Domain Controller RDP:\n"
        instructions += f"   ssh -L 3389:{dc_ip}:3389 azureuser@{jumpbox_ip}\n"
        instructions += "   Then RDP to: localhost:3389\n\n"

    # Workstations
    if "workstation_private_ips" in outputs:
        try:
            ws_ips = json.loads(outputs["workstation_private_ips"])
            ws_names = json.loads(outputs.get("workstation_names", "[]"))
            instructions += _format_vm_connections(
                ws_ips, ws_names, jumpbox_ip, 3390, "3. Workstation RDP"
            )
        except json.JSONDecodeError:
            ws_ip = outputs.get("workstation_private_ip", "N/A")
            instructions += "3. Workstation RDP:\n"
            instructions += f"   ssh -L 3390:{ws_ip}:3389 azureuser@{jumpbox_ip}\n"
            instructions += "   Then RDP to: localhost:3390\n\n"
    else:
        ws_ip = outputs.get("workstation_private_ip", "N/A")
        instructions += "3. Workstation RDP:\n"
        instructions += f"   ssh -L 3390:{ws_ip}:3389 azureuser@{jumpbox_ip}\n"
        instructions += "   Then RDP to: localhost:3390\n\n"

    # Servers
    if "server_private_ips" in outputs:
        try:
            srv_ips = json.loads(outputs["server_private_ips"])
            srv_names = json.loads(outputs.get("server_names", "[]"))
            if srv_ips:
                instructions += _format_vm_connections(
                    srv_ips, srv_names, jumpbox_ip, 3400, "4. Server RDP"
                )
        except json.JSONDecodeError:
            pass

    instructions += f"Username: {admin_username}\n"
    instructions += f"Domain: {domain_name}"
    return instructions


@cli.command()
@click.pass_context
def connect(ctx: click.Context) -> None:
    """Show connection information."""
    config = ctx.obj["config"]
    console = ctx.obj["console"]

    async def run_connect() -> None:
        manager = DeploymentManager(config)
        status_info = await manager.status()

        if "terraform_outputs" not in status_info:
            console.print(
                Panel.fit("No deployment found. Run 'deploy' first.", style="bold red")
            )
            return

        outputs = status_info["terraform_outputs"]
        if not isinstance(outputs, dict):
            console.print(
                Panel.fit("Invalid terraform outputs format.", style="bold red")
            )
            return

        instructions = _build_connection_instructions(outputs)
        console.print(
            Panel(instructions, title="Connection Information", style="bold blue")
        )

    asyncio.run(run_connect())


if __name__ == "__main__":
    cli()
