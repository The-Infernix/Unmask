import torch
import platform
import subprocess
import json
import logging

logger = logging.getLogger(__name__)

class AMDOptimizer:
    def __init__(self):
        self.has_amd_gpu = False
        self.gpu_name = "Not detected"
        self.rocm_version = None
        self.optimization_level = "CPU Only"
        
    def detect_amd_hardware(self):
        """Detect AMD GPU and ROCm installation"""
        try:
            # Check for AMD GPU via torch
            if torch.cuda.is_available():
                gpu_name = torch.cuda.get_device_name(0).lower()
                if 'amd' in gpu_name or 'radeon' in gpu_name or 'instinct' in gpu_name:
                    self.has_amd_gpu = True
                    self.gpu_name = torch.cuda.get_device_name(0)
                    self.optimization_level = "AMD GPU with ROCm"
                    
                    # Get ROCm version
                    try:
                        result = subprocess.run(['rocm-smi', '--version'], 
                                              capture_output=True, text=True)
                        self.roc_version = result.stdout.strip()
                    except:
                        self.roc_version = "ROCm detected"
            
            # Check for Ryzen AI (NPU) on Windows
            elif platform.system() == "Windows":
                try:
                    # Check for AMD Ryzen AI driver
                    result = subprocess.run(['wmic', 'path', 'win32_videocontroller', 
                                           'get', 'name'], capture_output=True, text=True)
                    if 'amd' in result.stdout.lower() or 'radeon' in result.stdout.lower():
                        self.has_amd_gpu = True
                        self.gpu_name = "AMD Integrated Graphics"
                        self.optimization_level = "AMD Ryzen (NPU capable)"
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"AMD detection error: {e}")
            
        return {
            "has_amd_gpu": self.has_amd_gpu,
            "gpu_name": self.gpu_name,
            "optimization_level": self.optimization_level,
            "roc_version": getattr(self, 'roc_version', None)
        }
    
    def optimize_model_for_amd(self, model):
        """Apply AMD-specific optimizations"""
        if self.has_amd_gpu and torch.cuda.is_available():
            # Move to GPU
            model = model.cuda()
            
            # Use mixed precision for faster inference
            model = model.half()
            
            # Optimize for AMD architecture
            if hasattr(torch.backends, 'cudnn'):
                torch.backends.cudnn.benchmark = True
                torch.backends.cudnn.deterministic = False
            
            logger.info(f"✅ Model optimized for {self.gpu_name}")
        
        return model
    
    def get_performance_stats(self):
        """Get real-time performance metrics"""
        stats = {
            "device": str(torch.cuda.get_device_properties(0) if torch.cuda.is_available() else "CPU"),
            "memory_used": None,
            "temperature": None
        }
        
        if self.has_amd_gpu and torch.cuda.is_available():
            # Get GPU memory usage
            stats["memory_used"] = f"{torch.cuda.memory_allocated(0) / 1024**2:.1f} MB"
            stats["memory_total"] = f"{torch.cuda.get_device_properties(0).total_memory / 1024**2:.1f} MB"
            
            # Try to get temperature (requires rocm-smi)
            try:
                result = subprocess.run(['rocm-smi', '--showtemp'], 
                                      capture_output=True, text=True)
                stats["temperature"] = result.stdout.strip()
            except:
                pass
                
        return stats