#!/usr/bin/env python3
"""
Calculate real checksums for Maven artifacts in Hermeto artifacts.lock.yaml.

This script downloads Maven artifacts and calculates their actual SHA256 checksums,
then updates the artifacts.lock.yaml file with the real checksums.
"""

import yaml
import hashlib
import requests
import tempfile
import os
from typing import Dict, List
from urllib.parse import urljoin

def calculate_sha256(file_path: str) -> str:
    """Calculate SHA256 checksum of a file."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        # Read the file in chunks to handle large files efficiently
        for chunk in iter(lambda: f.read(4096), b""):
            sha256_hash.update(chunk)
    return sha256_hash.hexdigest()

def generate_maven_url(attributes: Dict[str, str]) -> str:
    """Generate Maven repository URL for an artifact."""
    group_id = attributes['group_id']
    artifact_id = attributes['artifact_id']
    version = attributes['version']
    artifact_type = attributes.get('type', 'jar')
    classifier = attributes.get('classifier')
    repository_url = attributes['repository_url']

    group_path = group_id.replace('.', '/')

    filename = f"{artifact_id}-{version}"
    if classifier:
        filename += f"-{classifier}"
    filename += f".{artifact_type}"

    return f"{repository_url}/{group_path}/{artifact_id}/{version}/{filename}"

def download_artifact(url: str, temp_dir: str) -> str:
    """Download artifact and return path to downloaded file."""
    print(f"  Downloading: {url}")

    try:
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()

        # Create temporary file
        temp_file = os.path.join(temp_dir, os.path.basename(url))

        with open(temp_file, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        return temp_file

    except requests.exceptions.RequestException as e:
        print(f"    Error downloading {url}: {e}")
        return None

def update_checksums(artifacts_file: str = 'artifacts.lock.yaml') -> None:
    """Update checksums in artifacts.lock.yaml with real values."""

    # Load existing artifacts file
    try:
        with open(artifacts_file, 'r') as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        print(f"Error: {artifacts_file} not found. Run maven-to-hermeto.py first.")
        return

    artifacts = config.get('artifacts', [])
    if not artifacts:
        print("No artifacts found in configuration.")
        return

    print(f"Calculating checksums for {len(artifacts)} artifacts...")

    with tempfile.TemporaryDirectory() as temp_dir:
        updated_count = 0
        failed_count = 0

        for i, artifact in enumerate(artifacts, 1):
            print(f"\n[{i}/{len(artifacts)}] Processing {artifact['filename']}")

            # Generate download URL
            url = generate_maven_url(artifact['attributes'])

            # Download artifact
            temp_file = download_artifact(url, temp_dir)

            if temp_file:
                try:
                    # Calculate real checksum
                    checksum = calculate_sha256(temp_file)
                    artifact['checksum'] = f"sha256:{checksum}"
                    updated_count += 1
                    print(f"    ✓ Checksum: sha256:{checksum}")
                except Exception as e:
                    print(f"    ✗ Error calculating checksum: {e}")
                    failed_count += 1
            else:
                failed_count += 1

    # Save updated configuration
    if updated_count > 0:
        backup_file = f"{artifacts_file}.backup"
        print(f"\nCreating backup: {backup_file}")

        # Create backup
        with open(backup_file, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)

        # Save updated file
        with open(artifacts_file, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)

        print(f"\nCompleted!")
        print(f"✓ Updated checksums: {updated_count}")
        print(f"✗ Failed downloads: {failed_count}")
        print(f"📄 Updated file: {artifacts_file}")
        print(f"💾 Backup created: {backup_file}")
    else:
        print(f"\nNo checksums were updated. All downloads failed.")

def verify_checksums(artifacts_file: str = 'artifacts.lock.yaml') -> None:
    """Verify existing checksums by re-downloading and checking."""

    try:
        with open(artifacts_file, 'r') as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        print(f"Error: {artifacts_file} not found.")
        return

    artifacts = config.get('artifacts', [])
    if not artifacts:
        print("No artifacts found in configuration.")
        return

    print(f"Verifying checksums for {len(artifacts)} artifacts...")

    with tempfile.TemporaryDirectory() as temp_dir:
        verified_count = 0
        failed_count = 0

        for i, artifact in enumerate(artifacts, 1):
            print(f"\n[{i}/{len(artifacts)}] Verifying {artifact['filename']}")

            expected_checksum = artifact.get('checksum', '').replace('sha256:', '')
            if not expected_checksum:
                print(f"    ⚠ No checksum found")
                continue

            # Generate download URL
            url = generate_maven_url(artifact['attributes'])

            # Download artifact
            temp_file = download_artifact(url, temp_dir)

            if temp_file:
                try:
                    actual_checksum = calculate_sha256(temp_file)
                    if actual_checksum == expected_checksum:
                        print(f"    ✓ Checksum verified")
                        verified_count += 1
                    else:
                        print(f"    ✗ Checksum mismatch!")
                        print(f"      Expected: {expected_checksum}")
                        print(f"      Actual:   {actual_checksum}")
                        failed_count += 1
                except Exception as e:
                    print(f"    ✗ Error calculating checksum: {e}")
                    failed_count += 1
            else:
                failed_count += 1

        print(f"\nVerification completed!")
        print(f"✓ Verified: {verified_count}")
        print(f"✗ Failed: {failed_count}")

def main():
    """Main function."""
    import sys

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python3 calculate-checksums.py update    # Update checksums in artifacts.lock.yaml")
        print("  python3 calculate-checksums.py verify    # Verify existing checksums")
        return

    command = sys.argv[1].lower()

    if command == 'update':
        update_checksums()
    elif command == 'verify':
        verify_checksums()
    else:
        print(f"Unknown command: {command}")
        print("Use 'update' or 'verify'")

if __name__ == '__main__':
    main()