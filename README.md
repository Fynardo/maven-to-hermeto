# Maven to Hermeto Conversion for Hermetic Builds

This directory contains scripts to convert your Maven project dependencies into Hermeto-compatible `artifacts.lock.yaml` format for hermetic container builds.

## Overview

Hermeto doesn't natively support Maven projects, but it can work with Maven artifacts. These scripts bridge that gap by:

1. Parsing your Maven dependency tree
2. Converting dependencies to Hermeto's artifact format
3. Calculating proper checksums for hermetic builds

## Files

- `maven-to-hermeto.py` - Main conversion script
- `calculate-checksums.py` - Downloads artifacts and calculates real checksums
- `dependency-tree.txt` - Maven dependency tree output
- `artifacts.lock.yaml` - Generated Hermeto configuration
- `README-hermeto.md` - This documentation

## Quick Start

### 1. Generate Maven Dependency Tree

```bash
# Generate dependency tree
mvn dependency:tree -DoutputFile=dependency-tree.txt
```

### 2. Convert to Hermeto Format

```bash
# Convert Maven dependencies to Hermeto format
python3 maven-to-hermeto.py
```

This creates `artifacts.lock.yaml` with placeholder checksums.

### 3. Calculate Real Checksums

```bash
# Install required Python packages
pip3 install requests pyyaml

# Download artifacts and calculate real checksums
python3 calculate-checksums.py update
```

### 4. Verify Checksums (Optional)

```bash
# Verify all checksums are correct
python3 calculate-checksums.py verify
```

## Integration with Hermeto

### Using Hermeto in Your Container Build

1. **Install Hermeto** in your build environment:
   ```bash
   # See https://hermetoproject.github.io/hermeto/
   ```

2. **Run Hermeto before container build**:
   ```bash
   hermeto fetch artifacts.lock.yaml
   ```
   This downloads all Maven artifacts to `deps/generic/` with verified checksums.

3. **Mount dependencies in your container build**:
   ```dockerfile
   # In your Dockerfile or build script
   COPY deps/generic/ /opt/maven-deps/

   # Configure Maven to use local repository
   ENV MAVEN_OPTS="-Dmaven.repo.local=/opt/maven-deps"
   ```

### Example CI/CD Integration

```yaml
# Example GitHub Actions workflow
- name: Generate dependency tree
  run: mvn dependency:tree -DoutputFile=dependency-tree.txt

- name: Convert to Hermeto format
  run: python3 maven-to-hermeto.py

- name: Calculate checksums
  run: python3 calculate-checksums.py update

- name: Fetch dependencies with Hermeto
  run: hermeto fetch artifacts.lock.yaml

- name: Build container (now hermetic)
  run: docker build . --network=none  # No network access needed!
```

## Project Structure

Your current project structure:
```
notifications-backend/
├── pom.xml                    # Parent POM (com.redhat.cloud.notifications:notifications-parent:1.0.0-SNAPSHOT)
├── backend/                   # Main application module
├── common/                    # Common utilities
├── connector-*/               # Various connector modules
├── engine/                    # Notification engine
└── ... (other modules)
```

Key GAV coordinates found:
- **Group ID**: `com.redhat.cloud.notifications`
- **Artifact ID**: `notifications-parent`
- **Version**: `1.0.0-SNAPSHOT`
- **Framework**: Quarkus 3.26.4

## Generated Artifacts

The conversion found **49 unique dependencies** including:
- Quarkus framework components
- Jakarta EE APIs
- SmallRye libraries
- JaCoCo testing tools
- ASM bytecode manipulation
- And more...

## Troubleshooting

### Common Issues

1. **Download failures**: Some artifacts might not be publicly available
   - Check if you need authentication for private repositories
   - Consider using a local Maven repository mirror

2. **Network timeouts**: Large artifacts may timeout
   - Increase timeout values in `calculate-checksums.py`
   - Run script multiple times to retry failed downloads

3. **Checksum mismatches**: Rarely, checksums might not match
   - Run verification to identify problematic artifacts
   - Re-download specific artifacts manually if needed

### Manual Checksum Calculation

If automated checksum calculation fails for specific artifacts:

```bash
# Download manually
wget https://repo1.maven.org/maven2/io/quarkus/quarkus-core/3.26.4/quarkus-core-3.26.4.jar

# Calculate checksum
sha256sum quarkus-core-3.26.4.jar
```

## Benefits of Hermetic Builds

1. **Reproducibility**: Same inputs always produce same outputs
2. **Security**: No network access during build prevents tampering
3. **Reliability**: No dependency on external services during build
4. **Compliance**: Meet security requirements for air-gapped environments
5. **Speed**: No network downloads during build (after initial fetch)

## Next Steps

1. Test the generated `artifacts.lock.yaml` with Hermeto
2. Integrate into your CI/CD pipeline
3. Configure your container build to use pre-fetched dependencies
4. Set up regular dependency updates and checksum verification

## Support

For Hermeto-specific issues, see: https://hermetoproject.github.io/hermeto/

For questions about this conversion process, check the script comments or modify as needed for your specific requirements.
