import boto3
import json

import s3enforce


def main():
    sts_client = boto3.client('sts')
    account_id = sts_client.get_caller_identity()['Account']
    print(f"Account ID: {account_id}")

    bucket_name = 'my-week9-trail-bucket'
    s3enforce.CreateBucket(bucket_name)

    policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "AWSCloudTrailAclCheck20150319",
                "Effect": "Allow",
                "Principal": {"Service": "cloudtrail.amazonaws.com"},
                "Action": "s3:GetBucketAcl",
                "Resource": f"arn:aws:s3:::{bucket_name}"
            },
            {
                "Sid": "AWSCloudTrailWrite20150319",
                "Effect": "Allow",
                "Principal": {"Service": "cloudtrail.amazonaws.com"},
                "Action": "s3:PutObject",
                "Resource": f"arn:aws:s3:::{bucket_name}/AWSLogs/{account_id}/*",
                "Condition": {"StringEquals": {"s3:x-amz-acl": "bucket-owner-full-control"}}
            }
        ]
    }

    policy_string = json.dumps(policy)
    s3enforce.SetBucketPolicy(bucket_name=bucket_name, policy=policy_string)

    CreateTrail('my-week9-trail', bucket_name)

    # CreateTrail already calls start_logging, so stop logging first to simulate
    # logging being turned off (this is what the Lambda will later detect).
    StopLogging('my-week9-trail')

    # Enforce logging: if the trail is not logging, start it again; otherwise
    # report that nothing needed to change.
    if not GetTrailStatus('my-week9-trail'):
        StartLogging('my-week9-trail')
        print("Logging had been stopped. my-week9-trail has been started!")
    else:
        print("Logging is already enabled for my-week9-trail.")


def CreateTrail(trail_name, bucket_name):
    cloudtrail_client = boto3.client('cloudtrail')

    # Create the trail, tolerating an existing trail so the script can be re-run.
    try:
        response = cloudtrail_client.create_trail(
            Name=trail_name,
            S3BucketName=bucket_name
        )
    except cloudtrail_client.exceptions.TrailAlreadyExistsException:
        print(f"Trail '{trail_name}' already exists, continuing.")
        response = None

    # Creating a trail does not begin delivery of events; start_logging does.
    cloudtrail_client.start_logging(Name=trail_name)
    return response


def StartLogging(trail_name):
    # Turn logging back on for the existing trail.
    cloudtrail_client = boto3.client('cloudtrail')
    cloudtrail_client.start_logging(Name=trail_name)
    print(f"Logging has been started for '{trail_name}'.")


def StopLogging(trail_name):
    # Turn logging off for the trail so we can test the enforcement logic.
    cloudtrail_client = boto3.client('cloudtrail')
    cloudtrail_client.stop_logging(Name=trail_name)
    print(f"Logging has been stopped for '{trail_name}'.")


def GetTrailStatus(trail_name):
    # Read the trail's current logging state. Returns True when logging is on.
    cloudtrail_client = boto3.client('cloudtrail')

    # get_trail_status raises when the trail does not exist; convert that into a
    # NameError so callers (and the Lambda) get an obvious message.
    try:
        response = cloudtrail_client.get_trail_status(Name=trail_name)
    except cloudtrail_client.exceptions.TrailNotFoundException:
        raise NameError("That Cloutrail Trail was not found")

    return response['IsLogging']


if __name__ == "__main__":
    main()
