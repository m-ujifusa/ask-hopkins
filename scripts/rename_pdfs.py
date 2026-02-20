#!/usr/bin/env python3
"""
Rename Hopkins 2040 Comprehensive Plan PDFs to cleaner names.

This is a standalone script that only requires Python standard library.
"""

from pathlib import Path
from typing import Dict


# Mapping of old filenames to new clean names
FILENAME_MAPPING = {
    # Main chapters (numbered)
    "1. Introduction_202012301431565184.pdf": "hopkins-2040-introduction.pdf",
    "2. Built Environment - Land Use_202012301431288619.pdf": "hopkins-2040-land-use.pdf",
    "3. Built Environment - Transportation_202012301432184873.pdf": "hopkins-2040-transportation.pdf",
    "4. Built Environment - Housing_202012301432395187.pdf": "hopkins-2040-housing.pdf",
    "5. Social Environment - Quality of Life_202012301433310817.pdf": "hopkins-2040-quality-of-life.pdf",
    "6. Social Environment - Sense of Community_202012301433555038.pdf": "hopkins-2040-sense-of-community.pdf",
    "7. Natural Environment - Sustainability and Natural Resources_202012301434280666.pdf": "hopkins-2040-sustainability-and-natural-resources.pdf",
    "8. Natural Environment - Parks & Trails_202012301435061763.pdf": "hopkins-2040-parks-and-trails.pdf",
    "9. Economic Environment - Economic Competitiveness_202012301435326453.pdf": "hopkins-2040-economic-competitiveness.pdf",
    "10. Economic Environment - Downtown_202012301435570987.pdf": "hopkins-2040-downtown.pdf",
    "11. Implementation_202012301436345052.pdf": "hopkins-2040-implementation.pdf",

    # Appendices (A, B, C, etc.)
    "A1 - Community Profile (2)_202012301440286011.pdf": "hopkins-2040-appendix-a1-community-profile.pdf",
    "A2 - Community Engagement (2)_202012301447561676.pdf": "hopkins-2040-appendix-a2-community-engagement.pdf",
    "B1 - Land Use (2)_202012301440518200.pdf": "hopkins-2040-appendix-b1-land-use.pdf",
    "B2 - Transportation with app (1)_202012301439262880.pdf": "hopkins-2040-appendix-b2-transportation.pdf",
    "B3 - Housing (2)_202012301439573039.pdf": "hopkins-2040-appendix-b3-housing.pdf",
    "C1 - Quality of Life (2)_202012301440149916.pdf": "hopkins-2040-appendix-c1-quality-of-life.pdf",
    "C2 - Sense of Community (2)_202012301444068686.pdf": "hopkins-2040-appendix-c2-sense-of-community.pdf",
    "D1 - Sustainability and Natural Resources (2)_202012301444287126.pdf": "hopkins-2040-appendix-d1-sustainability-and-natural-resources.pdf",
    "D2 - Parks and Trails (1)_202012301444458690.pdf": "hopkins-2040-appendix-d2-parks-and-trails.pdf",
    "E1 - Economic Environment (1)_202012301443494624.pdf": "hopkins-2040-appendix-e1-economic-environment.pdf",
    "F1 - Implementation with app (1)_202012301447336361.pdf": "hopkins-2040-appendix-f1-implementation.pdf",
    "G1 - Comment Tracker (1)_202012301448116833.pdf": "hopkins-2040-appendix-g1-comment-tracker.pdf",
    "H1A - Approval Documents (1)_202012301449146839.pdf": "hopkins-2040-appendix-h1a-approval-documents.pdf",
    "WR1 - Water Resources Management with app (1)_202012301445469164.pdf": "hopkins-2040-appendix-wr1-water-resources-management.pdf",
    "WR2 - Water Supply with app (1)_202012301446295730.pdf": "hopkins-2040-appendix-wr2-water-supply.pdf",
    "WR3 - Sewer with app (1)_202012301446515576.pdf": "hopkins-2040-appendix-wr3-sewer.pdf",
}


def rename_files(docs_dir: Path, dry_run: bool = False) -> Dict[str, str]:
    """
    Rename PDF files to cleaner names.

    Args:
        docs_dir: Path to the comprehensive-plan directory
        dry_run: If True, only show what would be renamed without actually renaming

    Returns:
        Dictionary mapping old paths to new paths
    """
    renamed_files = {}

    print("=" * 80)
    if dry_run:
        print("FILE RENAMING (DRY RUN - NO CHANGES WILL BE MADE)")
    else:
        print("FILE RENAMING")
    print("=" * 80)
    print()

    for old_name, new_name in FILENAME_MAPPING.items():
        old_path = docs_dir / old_name
        new_path = docs_dir / new_name

        if not old_path.exists():
            print(f"⚠️  SKIP: {old_name}")
            print(f"    Reason: File not found")
            print()
            continue

        if new_path.exists():
            print(f"⚠️  SKIP: {old_name}")
            print(f"    Reason: Target already exists ({new_name})")
            print()
            renamed_files[str(old_path)] = str(new_path)
            continue

        if dry_run:
            print(f"📝 WOULD RENAME:")
            print(f"    FROM: {old_name}")
            print(f"    TO:   {new_name}")
            print()
        else:
            try:
                old_path.rename(new_path)
                print(f"✅ RENAMED:")
                print(f"    FROM: {old_name}")
                print(f"    TO:   {new_name}")
                print()
                renamed_files[str(old_path)] = str(new_path)
            except Exception as e:
                print(f"❌ ERROR: {old_name}")
                print(f"    {e}")
                print()

    return renamed_files


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Rename Hopkins 2040 Comprehensive Plan PDFs to cleaner names"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be renamed without actually renaming files"
    )
    parser.add_argument(
        "--docs-dir",
        type=str,
        default="docs/comprehensive-plan",
        help="Path to the comprehensive-plan directory (default: docs/comprehensive-plan)"
    )

    args = parser.parse_args()

    # Get the docs directory
    docs_dir = Path(args.docs_dir)
    if not docs_dir.exists():
        print(f"❌ Directory not found: {docs_dir}")
        return 1

    print(f"📁 Working directory: {docs_dir.absolute()}")
    print()

    # Rename files
    renamed_files = rename_files(docs_dir, dry_run=args.dry_run)

    # Summary
    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Files processed: {len(FILENAME_MAPPING)}")
    print(f"Files renamed: {len(renamed_files)}")
    print()

    if args.dry_run:
        print("This was a dry run. Use without --dry-run to actually rename files.")
    else:
        print("Done!")

    return 0


if __name__ == "__main__":
    exit(main())
