import json
import os
import pathlib
import datatier
import boto3

from configparser import ConfigParser

def lambda_handler(event, context):
  try:
    print("**STARTING**")
    print("**lambda: final_check_match**")
    print(event)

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
    # Check for user matches in database:
    #
    print("**Checking for user match to database**")

    sql = "SELECT userid, connectionid FROM users WHERE status = 'searching' LIMIT 2;"

    players = datatier.retrieve_all_rows(dbConn, sql)

    apigateway = boto3.client("apigatewaymanagementapi", endpoint_url="https://4tctkbuaze.execute-api.us-east-2.amazonaws.com/prod")

    # 
    # Check if there is a viable match
    #
    if len(players) < 2:
        print("**No viable match found**")
        return {
            'statusCode': 200,
            'body': json.dumps("No viable match found")
        }

    player1, player2 = players
        
    # Update player statuses
    sql = """
        UPDATE users
        SET status = 'playing', opponentid = %s
        WHERE connectionid = %s;"""
    datatier.perform_action(dbConn, sql, [player1[0], player2[1]])
    
    sql = """
        UPDATE users
        SET status = 'playing', opponentid = %s
        WHERE connectionid = %s;"""
    datatier.perform_action(dbConn, sql, [player2[0], player1[1]])
        
    print("**Match Started**")
    # Notify both players
    turn = "X"
    for player in [player1, player2]:
        apigateway.post_to_connection(
            ConnectionId=player[1],
            Data=json.dumps({
                "event": "matchFound", 
                "turn": turn, 
                "userid": player1[0] if player == player1 else player2[0], 
                "opponentid": player2[0] if player == player1 else player1[0]
            })
        )
        turn = "O"

    return {
        'statusCode': 200,
        'body': json.dumps("Match Found")
    }
    
  except Exception as err:
    print("**ERROR**")
    print(str(err))
    
    return {
      'statusCode': 500,
      'body': json.dumps(str(err))
    }
