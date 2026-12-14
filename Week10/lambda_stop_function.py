import json
import boto3


def Stop_EC2():
    ec2 = boto3.client('ec2')

    # Get every instance in the account/region.
    # Only stop instances tagged env=dev, matching automateEC2.py.
    response = ec2.describe_instances(
        Filters=[
            {
                'Name': 'tag:env',
                'Values': ['dev']
            }
        ]
    )

    instance_ids = []

    # The response is a list of reservations, and each reservation holds one or
    # more instances, so loop through both levels to reach each instance.
    for reservation in response['Reservations']:
        for instance in reservation['Instances']:
            print(instance['InstanceId'], instance['State']['Name'])
            instance_ids.append(instance['InstanceId'])

    print(instance_ids)

    if instance_ids:
        ec2.stop_instances(InstanceIds=instance_ids)

    return instance_ids


def lambda_handler(event, context):
    # TODO implement
    # Stop every instance and return the list of instance IDs that were stopped.
    stopped_instances = Stop_EC2()

    return {
        'statusCode': 200,
        'body': json.dumps(stopped_instances)
    }
