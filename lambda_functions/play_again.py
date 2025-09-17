import json
import os
import pathlib
import datatier
import boto3

from configparser import ConfigParser

def lambda_handler(event, context):
    try:
        print("**STARTING**")
        print("**lambda: final_play_again**")
        #
        # setup AWS based on config file:
        #
        config_file = 'tictactoeapp-config.ini'
        os.environ['AWS_SHARED_CREDENTIALS_FILE'] = config_file
        
        configur = ConfigParser()
        configur.read(config_file)
        
        #
        # configure for RDS access
        #
        rds_endpoint = configur.get('rds', 'endpoint')
        rds_portnum = int(configur.get('rds', 'port_number'))
        rds_username = configur.get('rds', 'user_name')
        rds_pwd = configur.get('rds', 'user_pwd')
        rds_dbname = configur.get('rds', 'db_name')
        
        #
        # open connection to the database:
        #
        print("**Opening connection**")
        print(event)
        userid = json.loads(event["body"])["userid"]
        connectionid = event["requestContext"]["connectionId"]

        dbConn = datatier.get_dbConn(rds_endpoint, rds_portnum, rds_username, rds_pwd, rds_dbname)

        sql = """
            UPDATE users SET status = 'searching' WHERE userid = %s;
            """
        datatier.perform_action(dbConn, sql, [userid])

        apigateway = boto3.client("apigatewaymanagementapi", endpoint_url="https://4tctkbuaze.execute-api.us-east-2.amazonaws.com/prod")

        apigateway.post_to_connection(
            ConnectionId=connectionid,
            Data=json.dumps({
                "event": "Status Updated", 
                "userid": userid,
                "status": "searching"
            })
        )
        print("**DONE**")
        return {
            'statusCode': 200,
            'body': json.dumps('success')
        }

    except Exception as err:
        print("**ERROR**")
        print(str(err))
        
        return {
        'statusCode': 500,
        'body': json.dumps(str(err))
        }
