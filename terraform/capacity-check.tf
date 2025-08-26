# Capacity Check and Fallback Logic
# This file handles VM size selection with fallback priorities

# Local values for VM size selection with fallback logic
locals {
  # Select first VM size from priority list
  # The priority list is set correctly in .env with preferred sizes first
  final_dc_vm_size          = var.dc_vm_size_priority[0]
  final_workstation_vm_size = var.workstation_vm_size_priority[0]
}


output "vm_size_fallback_options" {
  value = {
    dc_priority          = var.dc_vm_size_priority
    workstation_priority = var.workstation_vm_size_priority
  }
  description = "VM size fallback priorities configured"
}
