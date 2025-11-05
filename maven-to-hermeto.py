#!/usr/bin/env python3
"""
Convert Maven dependency tree to Hermeto artifacts.lock.yaml format.

This script parses the output of 'mvn dependency:tree' and generates
a Hermeto-compatible artifacts.lock.yaml file for hermetic builds.
"""

import re
import yaml
import hashlib
from typing import Dict, Set, List
from urllib.parse import urljoin

def parse_dependency_line(line: str) -> Dict[str, str]:
    """
    Parse a single dependency line from Maven dependency tree.

    Expected formats:
    - groupId:artifactId:type:version:scope
    - groupId:artifactId:type:classifier:version:scope
    """
    # Remove tree drawing characters
    cleaned = re.sub(r'^[|\s+\\-]+', '', line.strip())

    if not cleaned or not ':' in cleaned:
        return None

    parts = cleaned.split(':')

    if len(parts) == 5:
        # Format: groupId:artifactId:type:version:scope
        group_id, artifact_id, artifact_type, version, scope = parts
        classifier = None
    elif len(parts) == 6:
        # Format: groupId:artifactId:type:classifier:version:scope
        group_id, artifact_id, artifact_type, classifier, version, scope = parts
    else:
        return None

    return {
        'group_id': group_id,
        'artifact_id': artifact_id,
        'type': artifact_type,
        'classifier': classifier,
        'version': version,
        'scope': scope
    }

def generate_maven_url(group_id: str, artifact_id: str, version: str,
                      artifact_type: str = 'jar', classifier: str = None,
                      repository_url: str = 'https://repo1.maven.org/maven2') -> str:
    """Generate Maven repository URL for an artifact."""
    group_path = group_id.replace('.', '/')

    filename = f"{artifact_id}-{version}"
    if classifier:
        filename += f"-{classifier}"
    filename += f".{artifact_type}"

    return f"{repository_url}/{group_path}/{artifact_id}/{version}/{filename}"

def generate_filename(artifact_id: str, version: str, artifact_type: str = 'jar',
                     classifier: str = None) -> str:
    """Generate filename for the artifact."""
    filename = f"{artifact_id}-{version}"
    if classifier:
        filename += f"-{classifier}"
    filename += f".{artifact_type}"
    return filename

def generate_placeholder_checksum(group_id: str, artifact_id: str, version: str) -> str:
    """Generate a placeholder checksum based on GAV coordinates."""
    # This is a placeholder - in real scenarios you'd download and hash the file
    gav = f"{group_id}:{artifact_id}:{version}"
    return f"sha256:{hashlib.sha256(gav.encode()).hexdigest()}"

def convert_to_hermeto_format(dependencies: List[Dict[str, str]],
                             repository_url: str = 'https://repo1.maven.org/maven2') -> Dict:
    """Convert parsed dependencies to Hermeto artifacts.lock.yaml format."""

    artifacts = []

    for dep in dependencies:
        artifact = {
            'type': 'maven',
            'filename': generate_filename(
                dep['artifact_id'],
                dep['version'],
                dep['type'],
                dep.get('classifier')
            ),
            'attributes': {
                'repository_url': repository_url,
                'group_id': dep['group_id'],
                'artifact_id': dep['artifact_id'],
                'version': dep['version'],
                'type': dep['type']
            },
            'checksum': generate_placeholder_checksum(
                dep['group_id'],
                dep['artifact_id'],
                dep['version']
            )
        }

        # Add classifier if present
        if dep.get('classifier'):
            artifact['attributes']['classifier'] = dep['classifier']

        artifacts.append(artifact)

    return {
        'metadata': {
            'version': '1.0'
        },
        'artifacts': artifacts
    }

def main():
    """Main function to convert Maven dependencies to Hermeto format."""
    input_file = 'dependency-tree.txt'
    output_file = 'artifacts.lock.yaml'

    print(f"Reading dependencies from {input_file}...")

    # Parse dependencies
    dependencies = []
    seen_artifacts = set()  # To avoid duplicates

    try:
        with open(input_file, 'r') as f:
            for line_num, line in enumerate(f, 1):
                dep = parse_dependency_line(line)
                if dep:
                    # Create unique identifier to avoid duplicates
                    unique_id = f"{dep['group_id']}:{dep['artifact_id']}:{dep['version']}"
                    if dep.get('classifier'):
                        unique_id += f":{dep['classifier']}"

                    if unique_id not in seen_artifacts:
                        seen_artifacts.add(unique_id)
                        dependencies.append(dep)
                        print(f"  Found: {unique_id}")

    except FileNotFoundError:
        print(f"Error: {input_file} not found. Please run 'mvn dependency:tree -DoutputFile=dependency-tree.txt' first.")
        return

    print(f"\nProcessed {len(dependencies)} unique dependencies")

    # Convert to Hermeto format
    hermeto_config = convert_to_hermeto_format(dependencies)

    # Write YAML output
    print(f"Writing Hermeto configuration to {output_file}...")
    with open(output_file, 'w') as f:
        yaml.dump(hermeto_config, f, default_flow_style=False, sort_keys=False)

    print(f"\nConversion complete!")
    print(f"Generated {output_file} with {len(hermeto_config['artifacts'])} artifacts")
    print(f"\nNOTE: Checksums are placeholders. You'll need to:")
    print(f"1. Download each artifact")
    print(f"2. Calculate actual SHA256 checksums")
    print(f"3. Replace the placeholder checksums in {output_file}")
    print(f"\nAlternatively, consider using a tool like 'maven-dependency-plugin' with")
    print(f"'dependency:copy-dependencies' to download and verify artifacts.")

if __name__ == '__main__':
    main()