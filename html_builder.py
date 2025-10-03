import discord
import os
import aiohttp
import asyncio
import shutil
from datetime import datetime

PAGE_FRAMEWORK_LOCATION = "html_assets/html_start.txt"
MESSAGE_FRAMEWORK_LOCATION = "html_assets/message.txt"

OUTPUT_FILE_PATH = "out/index.html"
OUTPUT_IMAGES_FOLDER = "out/images/"

async def get_channel_messages(channel):

    messages = []
    async for message in channel.history(limit=None): # Set limit to None for all messages, or a number for a specific amount
        messages.append(message)

    return messages

async def get_and_save_uploaded_images(message):

    # Loop through each attachment in the message
    for attachment in message.attachments:
        # Check if it's an image
        if attachment.content_type and attachment.content_type.startswith("image/"):
            # Create a path to save the image
            file_path = os.path.join(OUTPUT_IMAGES_FOLDER, attachment.filename)

            # Download the image using aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(attachment.url) as resp:
                    if resp.status == 200:
                        with open(file_path, "wb") as f:
                            f.write(await resp.read())
                            print(f"Downloaded {attachment.filename} to {file_path}")
                    else:
                        print(f"Failed to download {attachment.filename}")

async def build_message_string(channel):

    output_string = ""

    with open(MESSAGE_FRAMEWORK_LOCATION, 'r', encoding="utf-8") as f:
        message_framework = f.read()

    messages = await get_channel_messages(channel)

    last_message_user = None
    last_message_body = None
    message_count = 0

    for message in messages:

        message_count = message_count + 1

        if last_message_user == None:
            last_message_user = message.author.display_name
            last_message_body = message.content
        if last_message_user == message.author.display_name and message_count < 20:
            last_message_body = last_message_body + "<br><br>" + message.content
        else:
            m = message_framework
            m = m.replace('[USER]', last_message_user, 1)
            m = m.replace('[BODY]', last_message_body, 1)
            output_string = output_string + m

            last_message_user = message.author.display_name
            last_message_body = message.content
            message_count = 0
        
        await get_and_save_uploaded_images(message)

    m = message_framework
    m = m.replace('[USER]', last_message_user, 1)
    m = m.replace('[BODY]', last_message_body, 1)
    output_string = output_string + m

    return output_string

async def zip_archive(channel):
    archive_name = "archives/" + channel.name + "-" + datetime.now().strftime("%Y-%m-%d--%H-%M-%S")
    shutil.make_archive(archive_name, 'zip', "out")

async def build_document(channel):

    os.makedirs(os.path.dirname(OUTPUT_FILE_PATH), exist_ok=True)
    os.makedirs(os.path.dirname(OUTPUT_IMAGES_FOLDER), exist_ok=True)
    shutil.copy("html_assets/style.css", "out/style.css")

    with open(PAGE_FRAMEWORK_LOCATION, 'r', encoding="utf-8") as f:
        document = f.read()
    
    document = document.replace('[CHANNEL_NAME]', channel.name, 1)
    
    message_string = await build_message_string(channel)

    document = document.replace('[MESSAGES]', message_string, 1)

    with open(OUTPUT_FILE_PATH, "w", encoding="utf-8") as f:
        f.write(document)

    await zip_archive(channel)
    shutil.rmtree("out")