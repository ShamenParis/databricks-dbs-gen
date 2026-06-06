# Lakeflow Connect Pipeline Generator

Automatically generate Databricks Asset Bundle configurations for Lakeflow Connect pipelines from simple YAML configuration files.

## Overview

This tool simplifies the creation of multi-destination Lakeflow Connect pipelines by:
- Generating complete Databricks Asset Bundle (DAB) configurations
- Supporting multiple database types (SQL Server, PostgreSQL, MySQL, Oracle, etc.)
- Creating gateway and ingestion pipelines automatically
- Managing multi-destination data flows from configuration
- Generating Unity Catalog setup scripts
- Providing deployment command sequences

## Prerequisites

1. **Databricks CLI** installed and configured
   ```bash
   # Install Databricks CLI
   pip install databricks-cli
   
   # Configure authentication (interactive - recommended)
   databricks auth login --host https://your-workspace.cloud.databricks.com
   
   # Or use token-based configuration
   databricks configure --token
   
   # Verify authentication
   databricks workspace ls /
   ```
   
   **Using an existing profile?** Set the profile environment variable:
   ```bash
   export DATABRICKS_CONFIG_PROFILE=ath-westus2-lakeflow-connect
   ```
   
   **Note**: For detailed authentication setup and profile management, see the "Databricks Authentication" section in QUICKSTART.md

2. **Unity Catalog Connections** created in your Databricks workspace
   - Create connections in Databricks UI: Catalog → External Data → Connections
   - Note the connection UUID and name for your configuration

3. **Python 3.8+** with required packages
   ```bash
   pip install -r requirements.txt
   ```

## Quick Start

### Step 1: Install Dependencies

```bash
cd lakeflow-connect
pip install -r requirements.txt
```

### Step 2: Configure Your Pipelines

Edit `config.yaml` with your specific settings:

```yaml
bundle:
  name: my_lakeflow_pipelines

unity_catalog:
  default_catalog: dev
  staging_schema: lakeflow_staging
  logs_schema: lakeflow_logs

pipelines:
  - name: adventureworks
    connection_id: <your-connection-uuid>  # Get from Databricks UI
    connection_name: adventureworks_sql_conn
    connection_type: sqlserver
    
    gateway:
      enabled: true
      storage_catalog: dev
      storage_schema: lakeflow_staging
      storage_name: advworks_gateway_storage
      target_schema: lakeflow_staging
    
    ingestion:
      enabled: true
      catalog: dev
      schema: lakeflow_logs
      
      destinations:
        - source_schema: SalesLT
          source_table: Customer
          destination_catalog: dev
          destination_schema: raw_customers
        
        - source_schema: SalesLT
          source_table: Product
          destination_catalog: dev
          destination_schema: raw_products
```

### Step 3: Generate Pipeline Files

```bash
python generate_pipeline.py
```

This creates:
- `generated/databricks.yml` - Databricks Asset Bundle configuration
- `generated/unity_catalog_setup.sql` - SQL to create required catalogs/schemas
- `generated/deploy_commands.sh` - Deployment command sequence

### Step 4: Set Up Unity Catalog

Run the generated SQL in your Databricks workspace:

```sql
-- Execute in Databricks SQL Editor or Notebook
CREATE CATALOG IF NOT EXISTS dev;
CREATE SCHEMA IF NOT EXISTS dev.lakeflow_staging;
CREATE SCHEMA IF NOT EXISTS dev.lakeflow_logs;
CREATE SCHEMA IF NOT EXISTS dev.raw_customers;
CREATE SCHEMA IF NOT EXISTS dev.raw_products;
```

### Step 5: Deploy and Run

```bash
# Copy the generated databricks.yml to your bundle root
cp generated/databricks.yml ../databricks.yml

# Navigate to your bundle directory
cd ..

# Validate the bundle
databricks bundle validate

# Deploy the bundle
databricks bundle deploy

# Run the gateway pipeline first
databricks bundle run adventureworks_gateway

# Then run the ingestion pipeline
databricks bundle run adventureworks_ingestion
```

## Project Structure

```
lakeflow-connect/
├── config.yaml                      # Your main configuration file
├── config.schema.yaml               # Configuration schema reference
├── generate_pipeline.py             # Main generator script
├── requirements.txt                 # Python dependencies
├── README.md                        # This file
│
├── templates/                       # Jinja2 templates
│   ├── databricks.yml.j2            # DAB configuration template
│   ├── unity_catalog_setup.sql.j2   # UC setup template
│   └── deploy_commands.sh.j2        # Deployment commands template
│
├── examples/                        # Example configurations
│   ├── sqlserver_example.yaml       # SQL Server example
│   ├── postgresql_example.yaml      # PostgreSQL example
│   ├── mysql_example.yaml           # MySQL example
│   └── multi_pipeline_example.yaml  # Multiple pipelines example
│
└── generated/                       # Generated files (created by script)
    ├── databricks.yml               # Generated DAB config
    ├── unity_catalog_setup.sql      # Generated UC setup
    └── deploy_commands.sh           # Generated deployment commands
```

## Configuration Guide

### Basic Structure

```yaml
bundle:
  name: string                    # Bundle name

unity_catalog:
  default_catalog: string         # Default catalog
  staging_schema: string          # Gateway staging schema
  logs_schema: string             # Pipeline logs schema

pipelines:
  - name: string                  # Pipeline name
    connection_id: string         # UC connection UUID
    connection_name: string       # UC connection name
    connection_type: string       # Database type
    gateway: {...}                # Gateway configuration
    ingestion: {...}              # Ingestion configuration
```

### Gateway Configuration

```yaml
gateway:
  enabled: true                   # Enable gateway pipeline
  storage_catalog: dev            # Catalog for gateway storage
  storage_schema: lakeflow_staging  # Schema for gateway storage
  storage_name: my_gateway_storage  # Gateway storage name
  target_schema: lakeflow_staging   # Target schema for staging
```

### Ingestion Configuration

```yaml
ingestion:
  enabled: true                   # Enable ingestion pipeline
  catalog: dev                    # Catalog for event logs
  schema: lakeflow_logs           # Schema for event logs
  
  destinations:
    - source_schema: SalesLT      # Source schema in database
      source_table: Customer      # Source table name
      destination_catalog: dev    # Target catalog
      destination_schema: raw_customers  # Target schema
      destination_table: customers  # Optional: override table name
```

## Examples

### Example 1: Single SQL Server Pipeline

See `examples/sqlserver_example.yaml` for a complete SQL Server configuration.

```bash
python generate_pipeline.py examples/sqlserver_example.yaml
```

### Example 2: PostgreSQL Pipeline

See `examples/postgresql_example.yaml` for PostgreSQL configuration.

```bash
python generate_pipeline.py examples/postgresql_example.yaml
```

### Example 3: Multiple Pipelines

See `examples/multi_pipeline_example.yaml` for configuring multiple pipelines from different sources.

```bash
python generate_pipeline.py examples/multi_pipeline_example.yaml
```

## Advanced Usage

### Validate Configuration Only

```bash
python generate_pipeline.py --validate-only
```

### Show Configuration Summary

```bash
python generate_pipeline.py --summary
```

### Use Custom Config File

```bash
python generate_pipeline.py my_custom_config.yaml
```

### Generate from Example

```bash
python generate_pipeline.py examples/postgresql_example.yaml
```

## Supported Connection Types

The generator supports all Databricks Lakeflow Connect connection types:

- **SQL Server** (`sqlserver`)
- **PostgreSQL** (`postgresql`)
- **MySQL** (`mysql`)
- **Oracle** (`oracle`)
- **Snowflake** (`snowflake`)
- **Amazon Redshift** (`redshift`)
- **Azure SQL Database** (`azuresql`)
- **Google BigQuery** (`bigquery`)

## Configuration Tips

### 1. Getting Connection IDs

Find your connection UUID in Databricks:
1. Navigate to **Catalog** → **External Data** → **Connections**
2. Click on your connection
3. Copy the UUID from the URL or connection details

### 2. Schema Organization

Organize your Unity Catalog schemas by purpose:
- **Staging schemas**: `lakeflow_staging` - Gateway staging area
- **Log schemas**: `lakeflow_logs` - Pipeline event logs
- **Raw/Bronze schemas**: `raw_*` - Initial ingested data
- **Processed schemas**: `silver_*`, `gold_*` - Transformed data

### 3. Multi-Destination Best Practices

- Group related tables into the same destination schema
- Use descriptive schema names (e.g., `raw_customers`, `raw_orders`)
- Consider data freshness requirements when grouping destinations
- Keep transaction-related tables in the same schema for joins

### 4. Pipeline Naming

Use clear, descriptive pipeline names:
- Include the source system: `crm_sqlserver`, `erp_postgres`
- Use consistent naming: `<source>_<database>` or `<department>_<system>`
- Avoid spaces and special characters

## Troubleshooting

### Issue: Connection ID not found

**Solution**: Verify your connection UUID in Databricks UI under Catalog → External Data → Connections

### Issue: Schema doesn't exist

**Solution**: Run the generated `unity_catalog_setup.sql` script before deploying pipelines

### Issue: Permission denied

**Solution**: Ensure you have:
- `CREATE` permissions on the target catalogs
- `USE CATALOG` and `USE SCHEMA` permissions
- Proper role assignments in Unity Catalog

### Issue: Gateway pipeline fails

**Solution**:
1. Verify connection is active and credentials are valid
2. Check network connectivity from Databricks to source database
3. Verify source schema and table names are correct
4. Review gateway logs in Databricks UI

### Issue: Ingestion pipeline fails

**Solution**:
1. Ensure gateway pipeline has run successfully first
2. Verify connection name matches the connection created in Databricks
3. Check destination schemas exist in Unity Catalog
4. Review ingestion logs for specific error messages

## Additional Resources

- [Lakeflow Connect Documentation](https://learn.microsoft.com/en-us/azure/databricks/ingestion/lakeflow-connect/)
- [Multi-Destination Pipelines](https://learn.microsoft.com/en-us/azure/databricks/ingestion/lakeflow-connect/multi-destination-pipeline)
- [Databricks Asset Bundles](https://docs.databricks.com/dev-tools/bundles/)
- [Unity Catalog Connections](https://docs.databricks.com/connect/unity-catalog/index.html)

## Contributing

This is a local testing tool. Feel free to:
- Customize templates in the `templates/` directory
- Add new examples in the `examples/` directory
- Extend the generator script for additional features
- Share your configurations with your team

## License

This tool is provided as-is for local testing and development purposes.

## Support

For issues with:
- **This generator tool**: Check configuration validation errors
- **Databricks Lakeflow Connect**: Refer to official documentation
- **Unity Catalog**: Contact your Databricks administrator
- **Connection issues**: Verify network and credentials with your database team

## Security Best Practices

### Protecting Your Credentials

The `.gitignore` file is configured to prevent accidentally committing sensitive files:

**Never commit these files:**
- `.databrickscfg` - Contains your Databricks authentication token
- `.env` files - May contain secrets or connection strings
- `*.token`, `*.credentials` - Personal access tokens
- Config backups - May contain sensitive connection information

**Safe to commit:**
- `config.yaml` - As long as it uses connection IDs (not passwords)
- Example files in `examples/` directory
- Template files in `templates/` directory

### Recommended Practices

1. **Use Connection IDs, not passwords** - Store credentials in Databricks Connections, reference by ID
2. **Rotate tokens regularly** - Generate new personal access tokens every 90 days
3. **Use separate workspaces** - Dev, staging, and production should have separate configs
4. **Review before commit** - Always check `git status` before committing
5. **Use environment variables** - For any sensitive values in automation scripts

### Verify Your .gitignore

Before your first commit:
```bash
# Check what will be committed
git status

# Should NOT see:
# - .databrickscfg
# - generated/ folder
# - Any files with tokens or credentials

# If you see sensitive files, they're in .gitignore
git check-ignore -v .databrickscfg
# Output: .gitignore:7:.databrickscfg    .databrickscfg
```

---

Happy data ingesting!
