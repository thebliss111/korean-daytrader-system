#!/usr/bin/env python3
"""
Real KI Data Integration Script
Integrates the working KI API data collection system from AI_stock_trader_bot3
"""

import os
import shutil
import asyncio
from pathlib import Path
from datetime import datetime, timedelta
import json

class RealDataIntegrator:
    """Integrates real KI data infrastructure into korean_daytrader_system"""
    
    def __init__(self):
        self.source_dir = Path("../AI_stock_trader_bot3")
        self.target_dir = Path(".")
        self.backup_dir = Path("backup_before_integration")
        
    def integrate_infrastructure(self):
        """Copy and integrate the KI data infrastructure"""
        print("🚀 Starting Real KI Data Integration...")
        
        # 1. Create backup
        self._create_backup()
        
        # 2. Copy data collection infrastructure
        self._copy_data_infrastructure()
        
        # 3. Copy API infrastructure
        self._copy_api_infrastructure()
        
        # 4. Copy existing database
        self._copy_database()
        
        # 5. Copy configuration
        self._copy_configuration()
        
        # 6. Update imports and paths
        self._update_imports()
        
        print("✅ Real data infrastructure integration complete!")
        print("\n📊 Next steps:")
        print("1. Run: python test_real_data_integration.py")
        print("2. Extend data collection: python scripts/extend_historical_data.py")
        print("3. Run real data backtest: python real_data_backtest.py")
        
    def _create_backup(self):
        """Create backup of current system"""
        if self.backup_dir.exists():
            shutil.rmtree(self.backup_dir)
        
        print("📦 Creating backup...")
        
        # Backup key directories
        for dir_name in ['src', 'scripts', 'data', 'config']:
            src_path = self.target_dir / dir_name
            if src_path.exists():
                backup_path = self.backup_dir / dir_name
                shutil.copytree(src_path, backup_path)
        
        print(f"✅ Backup created at {self.backup_dir}")
    
    def _copy_data_infrastructure(self):
        """Copy data collection infrastructure"""
        print("📊 Copying data collection infrastructure...")
        
        source_data_dir = self.source_dir / "src" / "data_collection"
        target_data_dir = self.target_dir / "src" / "data_collection"
        
        if source_data_dir.exists():
            if target_data_dir.exists():
                shutil.rmtree(target_data_dir)
            shutil.copytree(source_data_dir, target_data_dir)
            print(f"✅ Copied data collection from {source_data_dir}")
        
        # Copy scripts
        source_scripts = self.source_dir / "scripts" / "data_collection"
        target_scripts = self.target_dir / "scripts" / "data_collection"
        
        if source_scripts.exists():
            target_scripts.parent.mkdir(exist_ok=True)
            if target_scripts.exists():
                shutil.rmtree(target_scripts)
            shutil.copytree(source_scripts, target_scripts)
            print(f"✅ Copied data collection scripts")
    
    def _copy_api_infrastructure(self):
        """Copy KI API infrastructure"""
        print("🔌 Copying API infrastructure...")
        
        source_api_dir = self.source_dir / "src" / "api"
        target_api_dir = self.target_dir / "src" / "api"
        
        if source_api_dir.exists():
            if target_api_dir.exists():
                shutil.rmtree(target_api_dir)
            shutil.copytree(source_api_dir, target_api_dir)
            print(f"✅ Copied API infrastructure")
    
    def _copy_database(self):
        """Copy existing database with real data"""
        print("🗄️ Copying existing database...")
        
        source_db = self.source_dir / "data" / "historical_data.db"
        target_data_dir = self.target_dir / "data"
        target_data_dir.mkdir(exist_ok=True)
        target_db = target_data_dir / "historical_data.db"
        
        if source_db.exists():
            shutil.copy2(source_db, target_db)
            db_size = source_db.stat().st_size / (1024 * 1024)
            print(f"✅ Copied database ({db_size:.1f} MB) with real KI data")
        else:
            print("⚠️ No existing database found - will create new one")
    
    def _copy_configuration(self):
        """Copy relevant configuration files"""
        print("⚙️ Copying configuration...")
        
        # Copy .env if it exists (but don't overwrite)
        source_env = self.source_dir / ".env"
        target_env = self.target_dir / ".env"
        
        if source_env.exists() and not target_env.exists():
            shutil.copy2(source_env, target_env)
            print("✅ Copied .env configuration")
        
        # Copy config directory
        source_config = self.source_dir / "config"
        target_config = self.target_dir / "config"
        
        if source_config.exists():
            if target_config.exists():
                # Merge configs instead of overwriting
                self._merge_configs(source_config, target_config)
            else:
                shutil.copytree(source_config, target_config)
            print("✅ Copied/merged configuration files")
    
    def _merge_configs(self, source_dir, target_dir):
        """Merge configuration files"""
        for item in source_dir.iterdir():
            if item.is_file() and item.suffix == '.json':
                target_file = target_dir / item.name
                if target_file.exists():
                    # Merge JSON configs
                    try:
                        with open(item, 'r') as f:
                            source_config = json.load(f)
                        with open(target_file, 'r') as f:
                            target_config = json.load(f)
                        
                        # Merge (source takes precedence for KI API settings)
                        if 'api' in source_config:
                            target_config['api'] = source_config['api']
                        
                        with open(target_file, 'w') as f:
                            json.dump(target_config, f, indent=2)
                        
                        print(f"✅ Merged {item.name}")
                    except Exception as e:
                        print(f"⚠️ Could not merge {item.name}: {e}")
                else:
                    shutil.copy2(item, target_file)
    
    def _update_imports(self):
        """Update import statements in copied files"""
        print("🔧 Updating import statements...")
        
        # Files that need import updates
        files_to_update = [
            "src/data_collection/ki_data_collector.py",
            "src/data_collection/database_manager.py"
        ]
        
        for file_path in files_to_update:
            full_path = self.target_dir / file_path
            if full_path.exists():
                self._update_file_imports(full_path)
    
    def _update_file_imports(self, file_path):
        """Update imports in a specific file"""
        try:
            with open(file_path, 'r') as f:
                content = f.read()
            
            # Update relative imports to work in new structure
            content = content.replace(
                "from ..api.korea_investment.rest_client import KoreaInvestmentClient",
                "from ..api.korea_investment.rest_client import KoreaInvestmentClient"
            )
            content = content.replace(
                "from ..utils.logger import setup_logger",
                "from ..utils.logger import setup_logger"
            )
            
            with open(file_path, 'w') as f:
                f.write(content)
            
            print(f"✅ Updated imports in {file_path}")
        except Exception as e:
            print(f"⚠️ Could not update imports in {file_path}: {e}")

def main():
    """Main integration function"""
    integrator = RealDataIntegrator()
    integrator.integrate_infrastructure()

if __name__ == "__main__":
    main()