#!/usr/bin/env python3
"""
Lakeflow Connect Pipeline Generator

This script generates Databricks Asset Bundle files for Lakeflow Connect pipelines
based on a YAML configuration file.

Usage:
    python generate_pipeline.py                    # Uses config.yaml by default
    python generate_pipeline.py my_config.yaml     # Uses custom config file
    python generate_pipeline.py --validate-only    # Validate config without generating

Generated files:
    - databricks.yml: Databricks Asset Bundle configuration
    - unity_catalog_setup.sql: SQL commands to create required catalogs/schemas
    - deploy_commands.sh: Deployment command sequence
"""

import sys
import argparse
from pathlib import Path
from typing import Dict, Any, List
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape


class LakeflowPipelineGenerator:
    """Generate Lakeflow Connect pipeline configurations."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        Initialize the generator with a configuration file.
        
        Args:
            config_path: Path to the YAML configuration file
        """
        self.config_path = Path(config_path)
        self.base_dir = self.config_path.parent
        self.template_dir = self.base_dir / "templates"
        self.output_dir = self.base_dir / "generated"
        
        # Load configuration
        self.config = self._load_config()
        
        # Setup Jinja2 environment
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            autoescape=select_autoescape(),
            trim_blocks=True,
            lstrip_blocks=True
        )
        
    def _load_config(self) -> Dict[str, Any]:
        """Load and parse the YAML configuration file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        
        with open(self.config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        return config
    
    def validate_config(self) -> List[str]:
        """
        Validate the configuration file.
        
        Returns:
            List of validation errors (empty if valid)
        """
        errors = []
        
        # Check required top-level keys
        if 'bundle' not in self.config:
            errors.append("Missing 'bundle' section in configuration")
        elif 'name' not in self.config['bundle']:
            errors.append("Missing 'bundle.name' in configuration")
        
        if 'unity_catalog' not in self.config:
            errors.append("Missing 'unity_catalog' section in configuration")
        
        if 'pipelines' not in self.config:
            errors.append("Missing 'pipelines' section in configuration")
        elif not self.config['pipelines']:
            errors.append("No pipelines defined in configuration")
        else:
            # Validate each pipeline
            for idx, pipeline in enumerate(self.config['pipelines'], 1):
                pipeline_errors = self._validate_pipeline(pipeline, idx)
                errors.extend(pipeline_errors)
        
        return errors
    
    def _validate_pipeline(self, pipeline: Dict[str, Any], idx: int) -> List[str]:
        """Validate a single pipeline configuration."""
        errors = []
        prefix = f"Pipeline {idx}"
        
        # Check required fields
        required_fields = ['name', 'connection_name', 'connection_type', 'source_database']
        for field in required_fields:
            if field not in pipeline:
                errors.append(f"{prefix}: Missing required field '{field}'")
        
        # Gateway is now optional (not used in direct ingestion pattern)
        if 'gateway' in pipeline:
            if 'enabled' not in pipeline['gateway']:
                errors.append(f"{prefix}: Missing 'gateway.enabled' field")
            elif pipeline['gateway']['enabled']:
                gateway_required = ['storage_catalog', 'storage_schema', 'storage_name', 'target_schema']
                for field in gateway_required:
                    if field not in pipeline['gateway']:
                        errors.append(f"{prefix}: Missing 'gateway.{field}' field")
        
        # Check ingestion configuration
        if 'ingestion' in pipeline:
            if 'enabled' not in pipeline['ingestion']:
                errors.append(f"{prefix}: Missing 'ingestion.enabled' field")
            elif pipeline['ingestion']['enabled']:
                ingestion_required = ['catalog', 'schema', 'destinations']
                for field in ingestion_required:
                    if field not in pipeline['ingestion']:
                        errors.append(f"{prefix}: Missing 'ingestion.{field}' field")
                
                # Validate destinations
                if 'destinations' in pipeline['ingestion']:
                    if not pipeline['ingestion']['destinations']:
                        errors.append(f"{prefix}: No destinations defined in ingestion")
                    else:
                        for dest_idx, dest in enumerate(pipeline['ingestion']['destinations'], 1):
                            dest_required = ['source_schema', 'source_table', 
                                           'destination_catalog', 'destination_schema']
                            for field in dest_required:
                                if field not in dest:
                                    errors.append(
                                        f"{prefix}, Destination {dest_idx}: "
                                        f"Missing required field '{field}'"
                                    )
        else:
            errors.append(f"{prefix}: Missing 'ingestion' section")
        
        return errors
    
    def generate(self) -> None:
        """Generate all output files from templates."""
        # Create output directory
        self.output_dir.mkdir(exist_ok=True)
        
        print(f"Generating Lakeflow Connect pipeline files...")
        print(f"Configuration: {self.config_path}")
        print(f"Output directory: {self.output_dir}")
        print()
        
        # Generate databricks.yml
        self._generate_file('databricks.yml.j2', 'databricks.yml')
        
        # Generate Unity Catalog setup SQL
        self._generate_file('unity_catalog_setup.sql.j2', 'unity_catalog_setup.sql')
        
        # Generate deployment commands
        self._generate_file('deploy_commands.sh.j2', 'deploy_commands.sh')
        
        # Make deployment script executable
        deploy_script = self.output_dir / 'deploy_commands.sh'
        deploy_script.chmod(0o755)
        
        print()
        print("Generation complete!")
        print()
        print("Next steps:")
        print(f"  1. Review generated files in: {self.output_dir}/")
        print(f"  2. Run Unity Catalog setup: {self.output_dir}/unity_catalog_setup.sql")
        print(f"  3. Copy databricks.yml to your bundle root")
        print(f"  4. Run deployment commands: {self.output_dir}/deploy_commands.sh")
        
    def _generate_file(self, template_name: str, output_name: str) -> None:
        """Generate a single file from a template."""
        try:
            template = self.jinja_env.get_template(template_name)
            output = template.render(**self.config)
            
            output_path = self.output_dir / output_name
            with open(output_path, 'w') as f:
                f.write(output)
            
            print(f"Generated: {output_path}")
        except Exception as e:
            print(f"Error generating {output_name}: {e}", file=sys.stderr)
            raise
    
    def print_summary(self) -> None:
        """Print a summary of the configuration."""
        print("=" * 60)
        print("Configuration Summary")
        print("=" * 60)
        print(f"Bundle Name: {self.config['bundle']['name']}")
        print(f"Default Catalog: {self.config['unity_catalog']['default_catalog']}")
        print(f"Staging Schema: {self.config['unity_catalog']['staging_schema']}")
        print(f"Logs Schema: {self.config['unity_catalog']['logs_schema']}")
        print()
        print(f"Pipelines: {len(self.config['pipelines'])}")
        
        for idx, pipeline in enumerate(self.config['pipelines'], 1):
            print(f"\n  {idx}. {pipeline['name']} ({pipeline['connection_type']})")
            print(f"     Connection: {pipeline['connection_name']}")
            
            if pipeline.get('gateway', {}).get('enabled'):
                print(f"     Gateway enabled")
            
            if pipeline.get('ingestion', {}).get('enabled'):
                dest_count = len(pipeline['ingestion'].get('destinations', []))
                print(f"     Ingestion enabled ({dest_count} destinations)")
        
        print()
        print("=" * 60)


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description='Generate Databricks Lakeflow Connect pipeline configurations',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python generate_pipeline.py
  python generate_pipeline.py custom_config.yaml
  python generate_pipeline.py --validate-only
  python generate_pipeline.py --summary
        """
    )
    
    parser.add_argument(
        'config',
        nargs='?',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    
    parser.add_argument(
        '--validate-only',
        action='store_true',
        help='Only validate configuration without generating files'
    )
    
    parser.add_argument(
        '--summary',
        action='store_true',
        help='Print configuration summary without generating files'
    )
    
    args = parser.parse_args()
    
    try:
        # Initialize generator
        generator = LakeflowPipelineGenerator(args.config)
        
        # Validate configuration
        errors = generator.validate_config()
        if errors:
            print("Configuration validation failed:", file=sys.stderr)
            for error in errors:
                print(f"  - {error}", file=sys.stderr)
            sys.exit(1)
        
        print("Configuration validation passed")
        print()
        
        # Print summary if requested
        if args.summary:
            generator.print_summary()
            return
        
        # Generate files unless validate-only mode
        if not args.validate_only:
            generator.generate()
        
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
