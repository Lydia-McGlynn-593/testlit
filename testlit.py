import discord
import os
import requests
import asyncio
import time

TOKEN = os.environ.get("DISCORD_TOKEN", "your_discord_token_here")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "your_llm_api_key_here")
LLM_API_URL = "https://api.your-llm.com/v1/chat"  # Replace with your LLM API URL
CHANNEL_ID = 1467178448262008933  # Set your channel ID here

client = discord.Client()

async def generate_response(prompt):
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    
    data = {
        "prompt": prompt,
        "max_tokens": 150,
        "temperature": 0.7,
    }

    retry_attempts = 3
    for attempt in range(retry_attempts):
        response = requests.post(LLM_API_URL, headers=headers, json=data)

        if response.status_code == 200:
            return response.json().get("response", "I'm not sure how to respond to that.")

        elif response.status_code == 429:  # Rate limit exceeded
            wait_time = int(response.headers.get("Retry-After", 1))  # Get retry time or use 1s default
            print(f"LLM API rate limited. Waiting for {wait_time}s...")
            await asyncio.sleep(wait_time)
        
        else:
            print(f"LLM API error: {response.status_code} - {response.text}")
            return "Sorry, I'm having trouble communicating with the API."

    return "Failed to get a response after multiple attempts."

@client.event
async def on_ready():
    print(f"Logged in as {client.user}")

@client.event
async def on_message(message):
    if message.author == client.user:
        return  # Prevent the bot from responding to itself

    if message.channel.id == CHANNEL_ID:  # Ensure the message is from the correct channel
        response = await generate_response(message.content)
        await handle_discord_rate_limit(message.channel, response)

async def handle_discord_rate_limit(channel, response):
    retry_attempts = 3
    for attempt in range(retry_attempts):
        try:
            await channel.send(response)
            return  # Successful send
        except discord.Forbidden:
            print("Bot lacks permissions to send messages in this channel.")
            return
        except discord.HTTPException as e:
            if e.status == 429:  # Discord rate limit exceeded
                wait_time = int(e.response.headers.get("Retry-After", 1))  # Get retry time or use 1s default
                print(f"Discord rate limited. Waiting for {wait_time}s...")
                await asyncio.sleep(wait_time)
            else:
                print(f"Discord error: {e.status}")
                return

client.run(TOKEN)
