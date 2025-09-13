# YouDownload

A basic application that allows the user to download and play videos from YouTube using a URL. This project was last updated on 5/22/24.

### Purpose
The primary purpose of this app is to provide a simple way to download videos from YouTube. It also includes an integrated video player.

### Features
* **Video Download:** Download videos from YouTube using a given URL.
* **Integrated Player:** Play downloaded videos directly within the application.
* **Standalone Video Player:** Use the built-in video player without downloading any videos.

### Requirements
* **VLC Player:** You will need VLC player and its DLL files installed on your system to use this application.
* **DLL Path:** Remember to update the DLL path in the code to match your installation:
  
  `os.add_dll_directory(r'C:\Program Files\VideoLAN\VLC')`

### Notes
To understand the application's flow, it is recommended to read the comments and function names within the code.