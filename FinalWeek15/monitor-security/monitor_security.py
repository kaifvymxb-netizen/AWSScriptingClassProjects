#!/usr/bin/env python3
"""[AI-authored]
Audit EC2 security groups for port 22 (SSH) open to the internet.

For every EC2 instance:
  - List the security groups attached to it.
  - Check each security group's inbound rules for port 22.
  - If port 22 is open to 0.0.0.0/0 (the whole internet), revoke that rule.
  - If port 22 is open only to a specific IP/CIDR, leave it alone.

Requires boto3 and AWS credentials with ec2:DescribeInstances,
ec2:DescribeSecurityGroups, and ec2:RevokeSecurityGroupIngress permissions.
"""
#If you were to put this in AWS Lambda, you would need to add the following permissions to the Lambda execution role:
# - ec2:DescribeInstances
# - ec2:DescribeSecurityGroups  
# - ec2:RevokeSecurityGroupIngress      
# and create events to trigger the Lambda function on a schedule (e.g., using CloudWatch Events) 
# or in response to specific events (e.g., security group changes).
# Adding lines for SNS messaging, logging, etc. so that admins know when changes are made.
import boto3
from botocore.exceptions import ClientError

SSH_PORT = 22
OPEN_CIDR_V4 = "0.0.0.0/0"
OPEN_CIDR_V6 = "::/0"
OPEN_CIDRS = {OPEN_CIDR_V4, OPEN_CIDR_V6}


def open_port_22_to_internet(permission):
    """[AI] Return True if the given ingress permission exposes port 22 to the internet."""
    if permission.get("IpProtocol") not in ("tcp", "-1", "6"):
        return False

    from_port = permission.get("FromPort")
    to_port = permission.get("ToPort")

    # [AI] IpProtocol "-1" (all traffic) has no port range; treat as exposing every port.
    if permission.get("IpProtocol") == "-1":
        covers_ssh = True
    else:
        if from_port is None or to_port is None:
            return False
        covers_ssh = from_port <= SSH_PORT <= to_port

    if not covers_ssh:
        return False

    ranges = permission.get("IpRanges", []) + permission.get("Ipv6Ranges", [])
    for rng in ranges:
        if rng.get("CidrIp") in OPEN_CIDRS or rng.get("CidrIpv6") in OPEN_CIDRS:
            return True
    return False


def revoke_internet_ssh(ec2_client, group, permission):
    """[AI] Revoke a single ingress permission that exposes port 22 to the internet."""
    group_id = group["GroupId"]
    group_name = group.get("GroupName", group_id)

    params = {
        "GroupId": group_id,
        "IpPermissions": [
            {
                "IpProtocol": permission["IpProtocol"],
                "FromPort": permission.get("FromPort", SSH_PORT),
                "ToPort": permission.get("ToPort", SSH_PORT),
                "IpRanges": [
                    r for r in permission.get("IpRanges", [])
                    if r.get("CidrIp") in OPEN_CIDRS
                ],
                "Ipv6Ranges": [
                    r for r in permission.get("Ipv6Ranges", [])
                    if r.get("CidrIpv6") in OPEN_CIDRS
                ],
            }
        ],
    }

    print(f"    -> Revoking port 22 ingress on security group '{group_name}' ({group_id}) ...")
    try:
        ec2_client.revoke_security_group_ingress(**params)
        print(f"    -> SUCCESS: port 22 is no longer open to the internet on '{group_name}'.")
        return True
    except ClientError as error:
        print(f"    -> ERROR: failed to revoke port 22 on '{group_name}': {error}")
        return False


def main():
    ec2_client = boto3.client("ec2")

    print("=" * 70)
    print("EC2 SSH EXPOSURE AUDIT")
    print("=" * 70)

    print("\nStep 1: Listing all EC2 instances ...")
    instances = []
    paginator = ec2_client.get_paginator("describe_instances")
    for page in paginator.paginate():
        for reservation in page.get("Reservations", []):
            for instance in reservation.get("Instances", []):
                instances.append(instance)

    print(f"Found {len(instances)} EC2 instance(s).\n")

    if not instances:
        print("No EC2 instances found. Nothing to check.")
        return

    # [AI] Collect every security group attached to any instance (deduplicated).
    security_groups = {}
    for instance in instances:
        instance_id = instance["InstanceId"]
        instance_sgs = instance.get("SecurityGroups", [])
        if not instance_sgs:
            print(f"Instance {instance_id}: no security groups attached.")
            continue
        print(f"Instance {instance_id} has {len(instance_sgs)} security group(s): "
              f"{', '.join(sg['GroupName'] for sg in instance_sgs)}")
        for sg in instance_sgs:
            security_groups[sg["GroupId"]] = sg["GroupName"]

    print(f"\nStep 2: Checking {len(security_groups)} unique security group(s) "
          f"for port {SSH_PORT} exposure ...\n")

    for group_id, group_name in security_groups.items():
        print(f"Security group: '{group_name}' ({group_id})")

        try:
            response = ec2_client.describe_security_groups(GroupIds=[group_id])
        except ClientError as error:
            print(f"  ERROR: could not describe '{group_name}': {error}\n")
            continue

        if not response["SecurityGroups"]:
            print("  WARNING: security group not found.\n")
            continue

        group = response["SecurityGroups"][0]
        permissions = group.get("IpPermissions", [])

        offending = [p for p in permissions if open_port_22_to_internet(p)]

        if not offending:
            has_ssh_restricted = any(
                p.get("IpProtocol") in ("tcp", "-1", "6")
                and (
                    p.get("IpProtocol") == "-1"
                    or (
                        p.get("FromPort") is not None
                        and p.get("ToPort") is not None
                        and p.get("FromPort") <= SSH_PORT <= p.get("ToPort")
                    )
                )
                for p in permissions
            )
            if has_ssh_restricted:
                print(f"  OK: port {SSH_PORT} is allowed, but NOT open to the internet "
                      f"(restricted to specific IP addresses).")
            else:
                print(f"  OK: port {SSH_PORT} is not open at all.")
            print()
            continue

        print(f"  ALERT: port {SSH_PORT} IS OPEN TO THE INTERNET ({OPEN_CIDR_V4}).")

        for permission in offending:
            for rng in permission.get("IpRanges", []):
                if rng.get("CidrIp") in OPEN_CIDRS:
                    print(f"    Exposed range: {rng.get('CidrIp')}")
            for rng in permission.get("Ipv6Ranges", []):
                if rng.get("CidrIpv6") in OPEN_CIDRS:
                    print(f"    Exposed range: {rng.get('CidrIpv6')}")
            revoke_internet_ssh(ec2_client, group, permission)

        print()

    print("=" * 70)
    print("AUDIT COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    main()
