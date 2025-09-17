import json
import os
import pathlib
import datatier
import boto3

from configparser import ConfigParser

def lambda_handler(event, context):
    try:
        print("**STARTING**")
        print("**lambda: final_compute**")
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
        opponentid = json.loads(event["body"])["opponentid"]
        grid = json.loads(event["body"])["board"]
        wait = json.loads(event["body"])["wait"]

        if wait:
            # Nothing to do, wait until opponent has made a move
            return {
                'statusCode': 200,
                'body': json.dumps('wait')
            }

        #
        # Compute whether a user has won
        #
        win = compute(grid)

        dbConn = datatier.get_dbConn(rds_endpoint, rds_portnum, rds_username, rds_pwd, rds_dbname)
        apigateway = boto3.client("apigatewaymanagementapi", endpoint_url="https://4tctkbuaze.execute-api.us-east-2.amazonaws.com/prod")
        if win == 0:
            sql = """
                SELECT * FROM users WHERE userid = %s;
                """
            
            player = datatier.retrieve_one_row(dbConn, sql, [opponentid])
            print(player)

            apigateway.post_to_connection(
                ConnectionId=player[1],
                Data=json.dumps({
                    "event": "Your Turn", 
                    "userid": player[0],
                    "opponentid": player[3],
                    "board": grid,
                    "win": 0
                })
            )
        elif win != -1:
            sql = "SELECT * FROM users WHERE userid = %s;"

            player1 = datatier.retrieve_one_row(dbConn, sql, [userid])
            player2 = datatier.retrieve_one_row(dbConn, sql, [opponentid])

            sql = """
                UPDATE users SET status = 'finished', opponentid = NULL WHERE userid in (%s, %s);
                """
            datatier.perform_action(dbConn, sql, [userid, opponentid])

            apigateway.post_to_connection(
                ConnectionId=player1[1],
                Data=json.dumps({
                    "event": "You Win",
                    "userid": player1[0],
                    "opponentid": player1[3],
                    "board": grid,
                    "win": 1
                })
            )

            apigateway.post_to_connection(
                ConnectionId=player2[1],
                Data=json.dumps({
                    "event": "You Lose",
                    "userid": player2[0],
                    "opponentid": player2[3],
                    "board": grid,
                    "win": -1
                })
            )

        else:
            sql = """
                SELECT * FROM users WHERE userid in (%s, %s);
                """
            players = datatier.retrieve_all_rows(dbConn, sql, [userid, opponentid])

            sql = """
                UPDATE users SET status = 'finished', opponentid = NULL WHERE userid in (%s, %s);
                """
            datatier.perform_action(dbConn, sql, [userid, opponentid])

            print(players)
            for player in players:
                apigateway.post_to_connection(
                    ConnectionId=player[1],
                    Data=json.dumps({
                        "event": "Draw", 
                        "userid": players[1][0],
                        "opponentid": players[1][3],
                        "board": grid,
                        "win": -2
                    })
                )
        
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

def compute(grid):
    print("grid", grid)
    # Check rows
    for row in range(3):
        if grid[row][0] == grid[row][1] == grid[row][2] != " ":
            return grid[row][0]

    # Check columns
    for col in range(3):
        if grid[0][col] == grid[1][col] == grid[2][col] != " ":
            return grid[0][col]

    # Check diagonals
    if grid[0][0] == grid[1][1] == grid[2][2] != " ":
        return grid[0][0]
    if grid[0][2] == grid[1][1] == grid[2][0] != " ":
        return grid[0][2]

    # No winner
    for row in grid:
        if " " in row:
            return 0

    # Draw
    return -1