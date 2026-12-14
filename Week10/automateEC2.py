import boto3


def Stop_EC2():
    ec2 = boto3.client('ec2')

    # Get every instance in the account/region.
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

    # The response is a list of reservations, and each reservation holds one or
    # more instances, so loop through both levels to reach each instance.
    for reservation in response['Reservations']:
        for instance in reservation['Instances']:
            print(instance['InstanceId'], instance['State']['Name'])
            instance_ids.append(instance['InstanceId'])

    print(instance_ids)

    if instance_ids:
        ec2.stop_instances(InstanceIds=instance_ids)
        # stop_instances returns immediately, and start_instances fails with
        # IncorrectInstanceState while an instance is still "stopping", so wait
        # for the stop to finish.
        ec2.get_waiter('instance_stopped').wait(InstanceIds=instance_ids)


def Start_EC2():
    ec2 = boto3.client('ec2')

    # Get every instance in the account/region.
    # Same env=dev filter as Stop_EC2, so only tagged instances are started.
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


if __name__ == "__main__":
    Stop_EC2()
    Start_EC2()
