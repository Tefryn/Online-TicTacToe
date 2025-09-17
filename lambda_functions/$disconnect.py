import json
import os
import pathlib
import boto3
import datatier

from configparser import ConfigParser

def lambda_handler(event, context):
    try:
        print("**STARTING**")
        print("**lambda: final_disconnect_user**")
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
        
        dbConn = datatier.get_dbConn(rds_endpoint, rds_portnum, rds_username, rds_pwd, rds_dbname)

        #
        # Delete user from database:
        #
        print("**Removing user from database**")
        connection_id = event["requestContext"]["connectionId"]
        
        sql = """
            SELECT *
            FROM users
            WHERE userid = (
                SELECT opponentid
                FROM users
                WHERE connectionid = %s
            );
            """
        opponent = datatier.retrieve_one_row(dbConn, sql, [connection_id])
        print("id:", connection_id)
        print(opponent)
        if opponent is not ():
            sql = """
                UPDATE users
                SET status = 'finished', opponentid = NULL
                WHERE userid = %s;
                """
            datatier.perform_action(dbConn, sql, [opponent[0]])

            apigateway = boto3.client("apigatewaymanagementapi", endpoint_url="https://4tctkbuaze.execute-api.us-east-2.amazonaws.com/prod")

            apigateway.post_to_connection(
                ConnectionId=opponent[1],
                Data=json.dumps({
                    "event": "Opponent Conceded - You win!", 
                    "win": 1
                })
            )

        sql = """
            DELETE FROM users 
            WHERE connectionid = %s;
            """
        datatier.perform_action(dbConn, sql, [connection_id])

        return {
        'statusCode': 200,
        'body': json.dumps("User removed")
        }   

    except Exception as err:
        print("**ERROR**")
        print(str(err))
        
        return {
        'statusCode': 500,
        'body': json.dumps(str(err))
        }
