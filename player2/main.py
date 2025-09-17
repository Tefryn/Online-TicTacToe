import pathlib
import logging
import sys
import os
import asyncio
import websockets

from configparser import ConfigParser

import asyncio
import websockets
import json

###################################################################
#
# Web Socket class
#
class WebSocketClient:
  def __init__(self, uri):
    self.uri = uri
    self.ws = None  # WebSocket connection object

  async def connect(self):
    # Establish a WebSocket connection and keep it open
    self.ws = await websockets.connect(self.uri)
    print("WebSocket connected!")

  async def send_message(self, message):
    # Send a message using the existing WebSocket connection
    if self.ws:
      await self.ws.send(json.dumps(message))
      #print(f"Sent: {message}")
      response = await self.ws.recv()
      #print(f"Received: {response}")
      return response
    else:
      print("WebSocket not connected!")
      return

  async def close(self):
    # Close the WebSocket connection
    if self.ws:
      await self.ws.close()
      print("WebSocket closed.")


############################################################
#
# draw_board
#
def draw_board(grid):
  # Draw the board
  print("\n\t    0   1   2\n")
  for i in range(3):
    print("\t" + str(i) + "   " + str(grid[i][0]) + " | " + str(grid[i][1]) + " | " + str(grid[i][2]))
    if i < 2:
      print("\t   ---+---+---")
  print()


############################################################
#
# run_game
#
async def run_game(ws_client):
  print("Searching for Match")
  response = await ws_client.send_message({"action": "check_match"})
  response = json.loads(response)
  turn = response["turn"]
  userid = response["userid"]
  print("Match found!")

  grid = [[" "," "," "], [" "," "," "], [" "," "," "]]

  # wait only during the very first turn - forces the player going second to enter limbo
  if(turn == "O"):
    msg = {
      "action": "compute",
      "userid": response["userid"],
      "opponentid": response["opponentid"],
      "board": grid,
      "wait": turn == "O"
    }
    draw_board(grid)
    response = await ws_client.send_message(msg)
    response = json.loads(response)
    

    # Unfortunately we don't know what lambda function will return response (Either compute or $Disconnect)
    try: # compute
      grid = response["board"]
    except: # $Disconnect - Opponent Conceded
      print("Game Over")
      draw_board(grid)
      print(response["event"])
      return userid

  # Player turn
  while True:
    print("It's your move, '" + turn + "':") 
  
    # Current board
    draw_board(grid)
    invalid_move = True
    while invalid_move:
      s = input("Choose a move> ")
      try:
        a = tuple(int(x) for x in s.split(","))
        if(grid[a[0]][a[1]] == " "):
          grid[a[0]][a[1]] = turn
          invalid_move = False
        else:
          print("Invalid move, please try again.")
      except:
        print("invalid input - Please enter tuple (e.g. '0,0')")

    msg = {
      "action": "compute",
      "userid": response["userid"],
      "opponentid": response["opponentid"],
      "board": grid,
      "wait": False
    }

    print("Waiting for opponent to make move:")
    # Board with new move
    draw_board(grid)
    response = await ws_client.send_message(msg)
    response = json.loads(response)
    try: 
      grid = response["board"]
      if response["win"] != 0:
        break
    except:
      break

  print("Game Over")
  try: 
    grid = response["board"]
  except:
    pass
  draw_board(grid)
  print(response["event"])
  return userid


############################################################
#
# main
#
async def main():
  ws_client = None
  try:
    print('** Welcome to Tic Tac Toe App **')
    print()

    # eliminate traceback so we just get error message:
    sys.tracebacklimit = 0

    #
    # we have one config files:
    # 
    #    1. tictactoeapp API endpoint
    #
    tictactoeapp_config_file = 'tictactoeapp-client-config.ini'

    print("First, enter name of tictactoeApp config file to use...")
    print("Press ENTER to use default, or")
    print("enter config file name>")
    s = input()

    if s == "":  # use default
      pass  # already set
    else:
      tictactoeapp_config_file = s

    #
    # Does config file exist?
    #
    if not pathlib.Path(tictactoeapp_config_file).is_file():
      print("**ERROR: tictactoeapp config file '", tictactoeapp_config_file, "' does not exist, exiting")
      sys.exit(0)

    #
    # Setup base URL to web service:
    #
    configur = ConfigParser()
    configur.read(tictactoeapp_config_file)
    baseurl = configur.get('websocket', 'uri')


    # Create an instance of the WebSocketClient
    ws_client = WebSocketClient(baseurl)

    await ws_client.connect()  # Connect once

    while True:
      userid = await run_game(ws_client)
      s = input("Would you like to play again? (Y/N)>")
      if(s != "Y"):
        break
      response = await ws_client.send_message({"action":"play_again", "userid":userid})

    # Close connection when done
    await ws_client.close()

    #
    # done
    #
    print()
    print('** done **')
    return

  except KeyboardInterrupt:
    print("\nInterrupted! Closing WebSocket...")
  except Exception as e:
    logging.error("**ERROR: main() failed:")
    logging.error(e)
  finally:
    if ws_client is not None:
      await ws_client.close()
    sys.exit(0)


if __name__ == '__main__':
  asyncio.run(main())
  