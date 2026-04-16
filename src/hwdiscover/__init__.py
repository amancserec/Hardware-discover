"""Hardware discovery and profiling package."""

from .service import HardwareDiscoveryService
from .kernel_config_service import KernelConfigService
from .bootloader_config_service import BootloaderConfigService
from .secure_boot_service import SecureBootService
from .application_compatibility_service import ApplicationCompatibilityService
from .cpu_optimization_service import CPUOptimizationService
from .input_control_service import InputControlService
from .memory_management_service import MemoryManagementService
from .network_stack_service import NetworkStackService
from .time_management_service import TimeManagementService
from .unified_resource_management_service import UnifiedResourceManagementService
from .unified_security_service import UnifiedSecurityService
from .universal_launcher_service import UniversalLauncherService
from .ai_assistant import ProjectAIAssistant
from .optimizer import OptimizationEngine, OptimizationPlan, OptimizationResult, WorkloadType
from .resource_control import ResourceDecision, ResourcePolicy, SystemdResourceController

__all__ = [
    "HardwareDiscoveryService",
    "BootloaderConfigService",
    "SecureBootService",
    "ApplicationCompatibilityService",
    "CPUOptimizationService",
    "InputControlService",
    "MemoryManagementService",
    "NetworkStackService",
    "TimeManagementService",
    "UnifiedResourceManagementService",
    "UnifiedSecurityService",
    "UniversalLauncherService",
    "ProjectAIAssistant",
    "KernelConfigService",
    "OptimizationEngine",
    "OptimizationPlan",
    "OptimizationResult",
    "ResourceDecision",
    "ResourcePolicy",
    "SystemdResourceController",
    "WorkloadType",
]
__version__ = "0.1.0"
