import json
import boto3


def Start_EC2():
    ec2 = boto3.client('ec2')

    # Only look at instances tagged env=dev so schedules can be selective.
    response = ec2.describe_instances(
        Filters=[
            {
                'Name': 'tag:env',
                'Values': ['dev']
            }
        ]
    )

    instance_ids = []

    # Flatten reservations -> instances and collect the instance IDs.
    for reservation in response['Reservations']:
        for instance in reservation['Instances']:
            print(instance['InstanceId'], instance['State']['Name'])
            instance_ids.append(instance['InstanceId'])

    print(instance_ids)

    if instance_ids:
        ec2.start_instances(InstanceIds=instance_ids)

    return instance_ids


def lambda_handler(event, context):
    # TODO implement
    # Start every env=dev instance and return the list of instance IDs started.
    started_instances = Start_EC2()

    return {
        'statusCode': 200,
        'body': json.dumps(started_instances)
    }
