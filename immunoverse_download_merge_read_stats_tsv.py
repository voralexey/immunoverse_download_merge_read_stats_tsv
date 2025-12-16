#!/usr/bin/env python3
"""
Archer Analysis Immune Repertoire Job Downloader
================================

Description:
------------
This script connects to an Archer Analysis instance via API, retrieves job metadata,
downloads immune repertoire summary files for all samples in the job, and
consolidates them into a single TSV file. It also downloads the R&D summary file
and saves all results in a timestamped output directory.

Usage:
------
    python3 download_ir_results.py -d <domain> -u <user_email> -j <job_id>

Example:
--------
    python3 download_ir_results.py -d analysis.archerdx.com -u user@example.com -j 12345

Requirements:
-------------
- Python 3.x
- pandas
- requests

Version:
--------
1.0.0

Date:
-----
UPDATED: 16 Dec 2025
"""


import os
import requests
import getpass
import datetime
import argparse
import json
import pandas as pd


def get_password():
    """Prompt user for password securely."""
    return getpass.getpass("Enter your password: ")


def create_output_directory():
    """Create a timestamped output directory."""
    timestr = datetime.datetime.now().strftime("%d_%m_%Y_%H%M%S")
    cwd = os.getcwd()
    outdir = os.path.join(cwd, timestr, "downloaded_results")

    if not os.path.exists(outdir):
        os.makedirs(outdir)

    return outdir


def fetch_job_info(domain, user, job_id, password):
    """Fetch job metadata including sample names."""
    base_url = f"https://{domain}/api/jobs/{job_id}/"
    response = requests.get(base_url, auth=(user, password))

    if response.status_code == 200:
        job_data = response.json()
        return job_data
    else:
        print(f"Failed to fetch job info. Status code: {response.status_code}")
        return None


def download_r_and_d_file(domain, user, job_id, password, output_dir):
    """Download Summary.r_and_d_results.txt."""
    summary_url = f"https://{domain}/api/jobs/{job_id}/job-directory-files/download/summaries/Summary.r_and_d_results.txt"
    response = requests.get(summary_url, auth=(user, password))

    if response.status_code == 200:
        file_path = os.path.join(output_dir, "Summary.r_and_d_results.txt")
        with open(file_path, "wb") as file:
            file.write(response.content)
        print(f"Summary file downloaded successfully: {file_path}")
    else:
        print("Failed to download Summary.r_and_d_results.txt.")


def download_immune_repertoire_files(domain, user, job_id, sample_names, password, output_dir):
    """Download immune repertoire summary files for all samples."""
    consolidated_data = []  # List to store data for consolidation

    for sample_name in sample_names:
        file_url = f"https://{domain}/api/jobs/{job_id}/job-directory-files/download/{sample_name}.molbar.trimmed.deduped.Immune_Repertoire_Results/{sample_name}.molbar.trimmed.deduped.Immune_repertoire.ImmuneRepertoireSummary.IR_aggregated_results.tsv"
        response = requests.get(file_url, auth=(user, password))

        if response.status_code == 200:
            file_path = os.path.join(output_dir, f"{sample_name}_IR_aggregated_results.tsv")
            with open(file_path, "wb") as file:
                file.write(response.content)
            print(f"Immune repertoire file downloaded successfully for {sample_name}: {file_path}")

            # Load file contents into DataFrame for consolidation
            df = pd.read_csv(file_path, sep="\t")
            df.insert(0, "Sample_Name", sample_name)  # Add sample name column
            consolidated_data.append(df)
        else:
            print(f"Failed to download immune repertoire file for sample {sample_name}.")

    # Create consolidated immune repertoire file
    if consolidated_data:
        final_df = pd.concat(consolidated_data, ignore_index=True)
        consolidated_file_path = os.path.join(output_dir, "Combined_Immune_Repertoire_Results.tsv")
        final_df.to_csv(consolidated_file_path, sep="\t", index=False)
        print(f"Consolidated immune repertoire file created successfully: {consolidated_file_path}")


# Parse command-line arguments
parser = argparse.ArgumentParser(description="Download job-related files and consolidate immune repertoire results.")
parser.add_argument("-d", "--domain", required=True, help="Domain of the analysis system")
parser.add_argument("-u", "--user", required=True, help="User email")
parser.add_argument("-j", "--job_id", required=True, help="Job ID")

args = parser.parse_args()

# Execute functions
password = get_password()
output_dir = create_output_directory()
job_data = fetch_job_info(args.domain, args.user, args.job_id, password)

if job_data:
    # Save job metadata
    json_file_name = os.path.join(output_dir, f"{args.job_id}_data.json")
    with open(json_file_name, 'w', encoding='utf-8') as f:
        json.dump(job_data, f, ensure_ascii=False, indent=4)

    # Retrieve sample names from job metadata
    samples = job_data['data']['samples']
    sample_names = [sample['name'] for sample in samples]

    print(f"\nFound {len(sample_names)} samples in the job:")
    print(sample_names)

    # Download required files
    download_r_and_d_file(args.domain, args.user, args.job_id, password, output_dir)
    download_immune_repertoire_files(args.domain, args.user, args.job_id, sample_names, password, output_dir)
