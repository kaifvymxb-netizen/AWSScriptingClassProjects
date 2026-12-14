import boto3

FUNCTION_NAME = 'Kai-StartEC2'


def Create_Lambda(function_name):
    # IAM client is used to look up the lab role the function will run as.
    iam_client = boto3.client('iam')
    lambda_client = boto3.client('lambda')

    role_response = iam_client.get_role(RoleName='LabRole')

    # Read the deployment package as bytes ('rb') for the ZipFile parameter.
    with open('lambda_start_function.zip', 'rb') as f:
        zipped_code = f.read()

    response = lambda_client.create_function(
        FunctionName=function_name,
        Timeout=15,
        Role=role_response['Role']['Arn'],
        Publish=True,
        PackageType='Zip',
        Runtime='python3.9',
        Code={
            'ZipFile': zipped_code
        },
        Handler='lambda_start_function.lambda_handler'
    )

    print(f"Created function: {response['FunctionName']}")
    return response


def Invoke_Lambda(function_name):
    lambda_client = boto3.client('lambda')

    # A freshly created function is "Pending" and cannot be invoked yet, so wait
    # until it reports Active before calling it.
    lambda_client.get_waiter('function_active').wait(FunctionName=function_name)

    response = lambda_client.invoke(FunctionName=function_name)

    print(f"Status: {response['StatusCode']}")
    print(f"Response: {response['Payload'].read().decode()}")

    return response


def main():
    lambda_client = boto3.client('lambda')

    # Only create the function when it does not already exist.
    function_names = [f['FunctionName'] for f in lambda_client.list_functions()['Functions']]

    if FUNCTION_NAME not in function_names:
        Create_Lambda(FUNCTION_NAME)
    else:
        print(f"Function already exists: {FUNCTION_NAME}")

    Invoke_Lambda(FUNCTION_NAME)


if __name__ == "__main__":
    main()
