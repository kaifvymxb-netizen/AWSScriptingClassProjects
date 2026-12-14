import boto3


# Return True when the trail is logging, False when logging is stopped.
# Raises NameError when the trail does not exist so the failure is obvious.
def GetTrailStatus(trail_name):
    cloudtrail_client = boto3.client('cloudtrail')

    try:
        response = cloudtrail_client.get_trail_status(Name=trail_name)
    except cloudtrail_client.exceptions.TrailNotFoundException:
        raise NameError("That Cloutrail Trail was not found")

    return response['IsLogging']


# Turn logging back on for the trail that EventBridge reported as stopped.
def StartLogging(trail_name):
    cloudtrail_client = boto3.client('cloudtrail')
    cloudtrail_client.start_logging(Name=trail_name)


def lambda_handler(event, context):
    # TODO implement
    # CloudTrail StopLogging events arrive from EventBridge; pull the trail name
    # out of the event and strip the "arn:aws:cloudtrail:...:trail/" prefix when
    # one is present so start_logging gets a plain trail name.
    trail = event['detail']['requestParameters']['name']

    if '/' in trail:
        trailName = trail.split('/')[1]
    else:
        trailName = trail

    # Enforce logging: if the trail is not logging, start it again.
    if not GetTrailStatus(trailName):
        StartLogging(trailName)
        print(f"Logging had been stopped.  {trailName} has been started!")
