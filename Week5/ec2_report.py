"""EC2 report generator.

Builds a CSV (and console) report of EC2 instances by paginating
describe_instances, flattening the reservations/instances hierarchy, and
filtering server-side so the API only returns the instances we care about.
"""

import boto3
import csv

# Output file for the report. Kept as a module-level default so callers can
# override it (useful for testing without clobbering a good export.csv).
DEFAULT_OUTPUT = "export.csv"


def Get_Instances(name="instance-state-name", value="running", require_running=True):
    """Return a flat list of EC2 instance dicts matching the given filter.

    Args:
        name: Filter name accepted by describe_instances (e.g.
            'instance-state-name', 'instance-type').
        value: Single value to filter on (e.g. 'running', 't2.micro').
        require_running: When True, an 'instance-state-name=running' filter is
            added on top of the caller's filter. Stopped/terminated instances
            have no public IP, so keeping the report running-only avoids the
            KeyError that Step 4 of the activity demonstrates.

    Returns:
        A list of instance dictionaries (one per instance, not per reservation).
    """
    ec2_client = boto3.client("ec2")

    # Build the filter list up front: AWS applies filters server-side, which is
    # cheaper and faster than pulling every instance and filtering locally.
    filters = [{"Name": name, "Values": [value]}]
    if require_running and name != "instance-state-name":
        filters.append({"Name": "instance-state-name", "Values": ["running"]})

    # describe_instances is paginated. The built-in paginator follows
    # NextToken for us, so we can just iterate over the page iterator and never
    # touch the token by hand.
    paginator = ec2_client.get_paginator("describe_instances")
    page_list = paginator.paginate(Filters=filters)

    response = []
    # Each page contains 'Reservations', and each reservation can hold multiple
    # instances, so we flatten both loops into one list of instances.
    for page in page_list:
        for reservation in page["Reservations"]:
            response.extend(reservation["Instances"])
    return response


def _instance_name(instance):
    """Pull the Name tag off an instance, or '' when the tag is missing."""
    for tag in instance.get("Tags", []):
        if tag["Key"] == "Name":
            return tag["Value"]
    return ""


def CSV_Writer(header, content, filename=DEFAULT_OUTPUT):
    """Write a list of dicts to a CSV file using DictWriter.

    Args:
        header: List of column names; also used as the DictWriter fieldnames.
        content: List of dictionaries whose keys match `header`.
        filename: Destination file (defaults to export.csv).
    """
    # newline='' is required on Windows so csv doesn't insert blank lines.
    with open(filename, "w", newline="") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=header)
        writer.writeheader()  # emits the header row from fieldnames
        for row in content:
            writer.writerow(row)  # one line per instance


def main():
    # Column order for both the CSV and the console report.
    header = [
        "InstanceId",
        "InstanceName",
        "InstanceType",
        "State",
        "PublicIpAddress",
        "MonitoringState",
    ]
    content = []

    # Step 5 test: filter by instance type. Get_Instances still adds the
    # running-state filter, so only live instances land in the report.
    for instance in Get_Instances("instance-type", "t2.micro"):
        name = _instance_name(instance)
        # State and Monitoring are nested dicts; take .Name / .State so the
        # report prints values instead of raw dictionaries.
        state = instance["State"]["Name"]
        monitoring = instance["Monitoring"]["State"]

        print(f"Instance Id: {instance['InstanceId']}")
        print(f"Instance Name: {name}")
        print(f"Instance Type: {instance['InstanceType']}")
        print(f"State: {state}")
        # Stopped instances have no public IP; fall back to "N/A" instead of
        # raising KeyError.
        print(f"Public IP Address: {instance.get('PublicIpAddress', 'N/A')}")
        print(f"Monitoring State: {monitoring}")
        print()  # blank line between instances for readability

        content.append(
            {
                "InstanceId": instance["InstanceId"],
                "InstanceName": name,
                "InstanceType": instance["InstanceType"],
                "State": state,
                "PublicIpAddress": instance.get("PublicIpAddress", "N/A"),
                "MonitoringState": monitoring,
            }
        )

    CSV_Writer(header, content)
    print(f"Wrote {len(content)} row(s) to {DEFAULT_OUTPUT}")


if __name__ == "__main__":
    main()
