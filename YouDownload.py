'''
Created By : Christian Merriman

Date : 5/22/24 (last update)

Purpose : Just a basic application that allows the user to download videos (with url) from YouTube.
It will give you the option to play the video once downloaded.
You can also just use the video player without downloading.

You will need VLC player and its DLL files installed to use.

Update accordingly : os.add_dll_directory(r'C:\Program Files\VideoLAN\VLC')

Read comments or function names, to understand flow of application.

'''

#from pytube import YouTube
from pytubefix import YouTube
import os
from os.path import exists as file_exists
import tkinter as tk
import tkinter.ttk as ttk
from tkinter import messagebox
from tkinter import filedialog as fd
from datetime import timedelta
import time
from PIL import Image, ImageTk
import requests
import cv2
import numpy as np

os.add_dll_directory(r'C:\Program Files\VideoLAN\VLC')
import vlc


DOWNLOAD_DIRECTORY = "downloads"
#apps background color
BACKGROUND_COLOR = "FloralWhite"

'''
    VideoProgressBar :
    Taken from : https://www.makeuseof.com/python-video-media-player-how-to-build/
'''
#class VideoProgressBar(ttk.Scale):
class VideoProgressBar(tk.Scale):
    def __init__(self, master, orientation, command, **kwargs):
        self.current_value = tk.DoubleVar()
        self.current_value.set(0)
        kwargs["showvalue"] = False
        super().__init__(
            master,
            from_=0.0,
            to=100.0,
            orient=orientation,#tk.HORIZONTAL,
            #length=800,
            resolution= 0.5,            
            command=command,
            variable=self.current_value,
            **kwargs,
        )

        #self.bind("<Button-1>", self.on_click)

        #stores if bar is pressed and its last value
        self.pressed = False
        self.last_value = 0

        self.bind("<ButtonPress>", self.on_press)
        self.bind("<ButtonRelease>", self.on_release)



    def on_click(self, event):
        if self.cget("state") == tk.NORMAL:
            value = (event.x / self.winfo_width()) * 100
            self.set(value)
            print('click')

    def on_press(self, event):
        print('pressed')
        self.pressed = True
        if self.cget("state") == tk.NORMAL:
            value = (event.x / self.winfo_width()) * 100
            self.set(value)
            print('click')

    def on_release(self, event):
        print('release')
        self.pressed = False

#Main class to run the youtube application
class YouDownload:

    def __init__(self) -> None:
        #init our GUI
        self.init_gui()

    def init_gui(self) -> None:
        #lets us know if our inits valid, to start app
        self.valid_init = True

        #get screen resolution
        self.screen_resolution = self.get_monitor_resolution()        
        
        #set dimensions and positions
        #set to middle of screen
        root_width = 800
        root_height = 700
        width = self.screen_resolution[0]
        height = self.screen_resolution[1]

        x_pos, y_pos = self.get_window_center_pos(self.screen_resolution[0], self.screen_resolution[1], root_width, root_height)

        #check screen size, to see if it fits into screen res
        if(width < root_width or height < root_height):
            #doesnt fit, so set init to False and return
            messagebox.showerror('Bad Screen Resoultion','Screen Resolution is too small. Need at least, 1920 x 1080.')
            self.valid_init = False
            return
        
        #create main window frame
        self.root_window = tk.Tk()

        #set our window geometry and settings
        self.root_window.geometry(str(root_width) + 'x' + str(root_height) + '+' + str(x_pos) + '+' + str(y_pos))
        self.root_window.title('YouDownload App')
        #self.root_window.resizable(width=False, height=False)
        self.root_window.configure(bg=BACKGROUND_COLOR)
        self.root_window.minsize(root_width, root_height)

        self.fullscreen_state = False
        self.root_window.bind("<Alt-Return>", self.toggle_fullscreen)
        self.root_window.bind("<Escape>", self.end_fullscreen)
        #self.root_window.bind('<Double-Button-1>', self.toggle_fullscreen)

        #create our window style
        self.style = ttk.Style()

        #set our windows theme
        if 'winnative' in self.style.theme_names():
            self.theme = 'winnative'
        else:
            self.theme = 'default'

        self.style.theme_use(self.theme)

        #setup 9 columns
        for i in range(10):
            self.root_window.columnconfigure(index=i, minsize=root_width/10, weight=1)

        #setup 10 rows
        for i in range(10):
            self.root_window.rowconfigure(index=i, minsize=root_height/10, weight=1)

        #init GUI
        #Menus
        self.init_gui_menus(self.root_window, self.style)

        #Video Label
        self.init_gui_video(self.root_window, self.style)

        #init Video Player
        self.init_video_player()

        #init gui labels
        self.init_gui_labels(self.root_window, self.style)

        #init buttons
        self.init_gui_buttons(self.root_window, self.style, root_width, root_height)

        #init VideoProgressBar
        self.init_gui_videoprogressbar(self.root_window, self.style)

        #init soundbar
        self.init_gui_videosoundbar(self.root_window, self.style)

        #set window to top most window and the focus
        self.root_window.attributes('-topmost', True)
        self.root_window.update()
        self.root_window.attributes('-topmost', False)        
        self.root_window.update()

        #method to call on windows close
        self.root_window.protocol("WM_DELETE_WINDOW", self.exit)

    def toggle_fullscreen(self, event=None):
        if not self.fullscreen_state:
            self.fullscreen_state = True
            self.root_window.attributes("-fullscreen", self.fullscreen_state)
            self.full_screen_button.configure(text="Fullscreen Off")
            self.fullscreen_adjust_widgets(True)        
        else:
            self.end_fullscreen()

        return

    def end_fullscreen(self, event=None):
        self.fullscreen_state = False
        self.root_window.attributes("-fullscreen", False)
        self.full_screen_button.configure(text="Fullscreen On")
        self.fullscreen_adjust_widgets(False)
        return "break"

    def init_gui_menus(self, root, style) -> None:
        #turns off dashed line at top of menu
        root.option_add('*tearOff', False)

        #create the roots menu
        self.root_menu = tk.Menu(root)
        root.config(menu=self.root_menu)

        #add our menu drop downs
        #file
        self.root_file_menu = tk.Menu(self.root_menu)
        self.root_menu.add_cascade(label='File', menu=self.root_file_menu, underline=0)# accelerator='Control+F')
        self.root_file_menu.add_command(label='Open Media File', command=self.open_media_file, underline=1)
        self.root_file_menu.add_separator()
        self.root_file_menu.add_command(label='Exit', command=self.exit, underline=1)

        #run
        self.root_run_menu = tk.Menu(self.root_menu)
        self.root_menu.add_cascade(label='Run', menu=self.root_run_menu, underline=0)
        self.root_run_menu.add_command(label='Download Youtube Video', underline=3, command=lambda: self.init_youtube_dowload_dialog(self.root_window, self.style))

        #help
        self.root_about_menu = tk.Menu(self.root_menu)
        self.root_menu.add_cascade(label='Help', menu=self.root_about_menu, underline=0)
        self.root_about_menu.add_command(label='About', underline=0, command=self.init_help_about_dialog)

    def init_gui_video(self, root, style) -> None:
        #webcam
        self.video_label = ttk.Label(root, background='black')
        self.video_label.grid(row=0, column=0, rowspan=8, columnspan=10, sticky= tk.NSEW)

        #self.video_label.bind('<Double-Button-1>', self.toggle_fullscreen)

    def init_gui_labels(self, root, style) -> None:
        self.time_label = tk.Label(
            root,
            text="00:00:00 / 00:00:00",
            font=("Arial", 12, "bold"),
            fg="#555555",
            #fg='blue',
            bg=BACKGROUND_COLOR,
        )
        self.time_label.grid(row=8, column=2, rowspan=1, columnspan=6, sticky= tk.EW)

        self.sound_bar_label = tk.Label(
            root,
            text="Volume",
            font=("Arial", 12, "bold"),
            fg="#555555",
            #fg='blue',
            bg=BACKGROUND_COLOR,
        )
        
        self.sound_bar_label.grid(row=8, column=7, rowspan=1, columnspan=1, sticky= tk.EW)


    def init_gui_buttons(self, root, style, root_width, root_height) -> None:

        #create frame for buttons
        self.root_button_frame = tk.Frame(root, bg=BACKGROUND_COLOR)
        
        #setup 10 columns
        for i in range(10):
            self.root_button_frame.columnconfigure(index=i, minsize=root_width/10, weight=1)

        self.root_button_frame.grid(row=9, column=0, rowspan=1, columnspan=10, sticky=tk.S)

        #play button
        self.play_button = tk.Button(
            self.root_button_frame,
            text="Play",
            font=("Arial", 12, "bold"),
            #bg="#4CAF50",
            bg="AntiqueWhite",
            fg="RoyalBlue2",
            activebackground='AntiqueWhite2',
            activeforeground='RoyalBlue4',
            command=lambda: self.play_video(False,0),
        )
        self.play_button.grid(row=0, column=2, rowspan=1, columnspan=1, sticky='sew', pady=5)#, padx=5, pady=5)

        #pause button
        self.pause_button = tk.Button(
            self.root_button_frame,
            text="Pause",
            font=("Arial", 12, "bold"),
            #bg="#FF9800",
            #fg="white",
            bg="AntiqueWhite",
            fg="RoyalBlue2",
            activebackground='AntiqueWhite2',
            activeforeground='RoyalBlue4',
            command=self.pause_video,
        )
        self.pause_button.grid(row=0, column=3, rowspan=1, columnspan=1, sticky='sew', pady=5)#, padx=10, pady=5)

        #stop button
        self.stop_button = tk.Button(
            self.root_button_frame,
            text="Stop",
            font=("Arial", 12, "bold"),
            #bg="#F44336",
            #fg="white",
            bg="AntiqueWhite",
            fg="RoyalBlue2",
            activebackground='AntiqueWhite2',
            activeforeground='RoyalBlue4',
            command=self.stop_video,
        )
        self.stop_button.grid(row=0, column=4, rowspan=1, columnspan=1, sticky='sew', pady=5)#, pady=5)

        #fast forward button
        self.fast_forward_button = tk.Button(
            self.root_button_frame,
            text="Fast Forward",
            font=("Arial", 12, "bold"),
            #bg="#2196F3",
            #fg="white",
            bg="AntiqueWhite",
            fg="RoyalBlue2",
            activebackground='AntiqueWhite2',
            activeforeground='RoyalBlue4',
            command=self.fast_forward_video,
        )
        
        self.fast_forward_button.bind('<ButtonPress-1>',self.button_held_fast_forward_video)
        self.fast_forward_button.bind('<ButtonRelease-1>',self.button_release_fast_forward_video)
        
        self.fast_forward_button.grid(row=0, column=5, rowspan=1, columnspan=2, sticky='sew', pady=5)#, padx=10, pady=5)
        
        #rewind button
        self.rewind_button = tk.Button(
            self.root_button_frame,
            text="Rewind",
            font=("Arial", 12, "bold"),
            #bg="#2196F3",
            #fg="white",
            bg="AntiqueWhite",
            fg="RoyalBlue2",
            activebackground='AntiqueWhite2',
            activeforeground='RoyalBlue4',
            command=self.rewind_video,
        )
        
        self.rewind_button.bind('<ButtonPress-1>',self.button_held_rewind_video)
        self.rewind_button.bind('<ButtonRelease-1>',self.button_release_rewind_video)

        self.rewind_button.grid(row=0, column=7, rowspan=1, columnspan=1, sticky='sew', pady=5)#, pady=5)
        
        #create our mute check button
        self.check_button_var = tk.IntVar()
        self.mute_checkbutton = tk.Checkbutton(
            root,
            text="Mute",
            variable=self.check_button_var,
            offvalue=0,
            onvalue=1,
            command=self.ischecked_mute_checkbutton,
            background=BACKGROUND_COLOR,
            activebackground=BACKGROUND_COLOR
        )

        self.mute_checkbutton.grid(row=8, column=6, rowspan=1, columnspan=1, sticky= tk.EW)

        #stop button
        self.full_screen_button = tk.Button(
            self.root_button_frame,
            text="Fullscreen On",
            font=("Arial", 12, "bold"),
            #bg="#F44336",
            #fg="white",
            bg="AntiqueWhite3",
            fg="RoyalBlue2",
            activebackground='AntiqueWhite4',
            activeforeground='RoyalBlue4',
            command=lambda: self.toggle_fullscreen(None)
        )
        self.full_screen_button.grid(row=0, column=0, rowspan=1, columnspan=2, sticky='nsew', pady=5, padx=10)#, pady=5)


    def ischecked_mute_checkbutton(self):
        #player has audio
        if self.check_button_var.get() == 0:
            self.media_player.audio_set_mute(False)
        #player is muted
        elif self.check_button_var.get() == 1:
            self.media_player.audio_set_mute(True)

    #adjusts widgets for entering and exiting fullscreen. set them to correct positions.
    def fullscreen_adjust_widgets(self, fullscreen):
        if fullscreen:
            self.video_label.grid(row=0, column=0, rowspan=9, columnspan=10, sticky= tk.NSEW)
            self.time_label.grid(row=9, column=2, rowspan=1, columnspan=6, sticky= tk.EW)
            self.progress_bar.grid(row=9, column=0, rowspan=1, columnspan=10, sticky='new')
            self.sound_bar.grid(row=9, column=8, rowspan=1, columnspan=2, sticky='ew')
            self.sound_bar_label.grid(row=9, column=7, rowspan=1, columnspan=1, sticky= tk.EW)
            self.mute_checkbutton.grid(row=9, column=6, rowspan=1, columnspan=1, sticky= tk.EW)
        else:
            self.video_label.grid(row=0, column=0, rowspan=8, columnspan=10, sticky= tk.NSEW)
            self.time_label.grid(row=8, column=2, rowspan=1, columnspan=6, sticky= tk.EW)
            self.progress_bar.grid(row=8, column=0, rowspan=1, columnspan=10, sticky='new')
            self.sound_bar.grid(row=8, column=8, rowspan=1, columnspan=2, sticky='ew')
            self.sound_bar_label.grid(row=8, column=7, rowspan=1, columnspan=1, sticky= tk.EW)
            self.mute_checkbutton.grid(row=8, column=6, rowspan=1, columnspan=1, sticky= tk.EW)


    #setup our videos progress bar
    def init_gui_videoprogressbar(self, root, style) -> None:
        self.progress_bar = VideoProgressBar(
            root, tk.HORIZONTAL, self.set_video_position, bg="#e0e0e0", highlightthickness=0
        )
        
        self.progress_bar.grid(row=8, column=0, rowspan=1, columnspan=10, sticky='new')

    def init_gui_videosoundbar(self, root, style) -> None:
        self.sound_bar = VideoProgressBar(
            root, tk.HORIZONTAL, self.set_video_audio, bg="#e0e0e0", highlightthickness=0
        )
        self.sound_bar.configure(length=200)
        self.sound_bar.set(100)
        self.sound_bar.grid(row=8, column=8, rowspan=1, columnspan=2, sticky='ew')

    '''
        get_duration_str : 
        Taken from : https://www.makeuseof.com/python-video-media-player-how-to-build/
    '''
    def get_duration_str(self):
        if self.playing_video:
            total_duration = self.media_player.get_length()
            #total_duration_str = str(timedelta(milliseconds=total_duration))[:-3]
            #total_duration_str = timedelta(milliseconds=total_duration)
            total_duration_str=str(timedelta(milliseconds=total_duration)).split('.', 2)[0]
            return total_duration_str
        return "00:00:00"
    
    '''
        get_window_center_pos :
        Gets our screens center position
    '''
    def get_window_center_pos(self, screenwidth, screenheight, windowwidth, windowheight) -> tuple:
        #set dimensions and positions
        #set to middle of screen
        x_pos = int((screenwidth - windowwidth) / 2)
        y_pos = int((screenheight - windowheight) / 2)

        return (x_pos, y_pos)

    #adjusts the position of the videos audio when video progress bar updates
    def set_video_audio(self, value):
        if self.playing_video and self.sound_bar.pressed and self.sound_bar.last_value != value:
            self.progress_bar.last_value = value
            self.media_player_volume = int(float(value))
            print(self.media_player_volume)          
            self.media_player.audio_set_volume(self.media_player_volume)

    '''
        set_video_position :
        Taken from : https://www.makeuseof.com/python-video-media-player-how-to-build/
        Used to set position for VideoProgressBar and updated for our use.

        Note : We use self.progress_bar.last_value to keep track of our values, incase someone holds 
        down the mouse button, it doesnt keep replaying and skipping video.
    '''
    def set_video_position(self, value):
        if self.playing_video and self.progress_bar.pressed and self.progress_bar.last_value != value:
            self.progress_bar.last_value = value
            position = int((float(value) / 100) * self.media_total_duration)
            print('position : ' + str(position))
            self.media_player.set_time(position)
            self.update_video_progress(position, False)

        elif not self.playing_video and self.current_media_file != None and self.progress_bar.pressed and self.progress_bar.last_value != value:
            self.progress_bar.last_value = value
            position = int((float(value) / 100) * self.media_total_duration)
            self.play_video(True, position)

    def get_monitor_resolution(self) -> list:
        """
        Gets the screen resoultion for current monitor. (works with multiple monitors)

        geometry (str): The standard Tk geometry string.
            [width]x[height]+[left]+[top]

        Returns:
            (list)
            [width, heigh, left, top]
        """
        root = tk.Tk()
        root.update_idletasks()
        root.attributes('-fullscreen', True)
        root.state('iconic')
        geometry = root.winfo_geometry()
        root.destroy()

        #create a list of the attributes
        #get our index positions
        indexes = []
        indexes.append(geometry.find('x'))
        indexes.append(geometry.find('+'))
        indexes.append(geometry.find('+', indexes[1]+1))

        #now sort the data
        width = int(geometry[:indexes[0]])
        height = int(geometry[indexes[0]+1:indexes[1]])
        left = int(geometry[indexes[1]+1:indexes[2]])
        right = int(geometry[indexes[2]+1:])

        #return geometry
        return [width, height, left, right]
    
    #initialize the run youtube download dialog
    def init_youtube_dowload_dialog(self, root, style) -> None:
        #if video is playing, stop it
        #self.stop_video()

        #create dialog
        self.youtube_download_dialog = tk.Toplevel()
        self.youtube_download_dialog.title('YouTube Downloader : Download any YouTube video.')
        self.youtube_download_dialog.resizable(width=True, height=True)
        self.youtube_download_dialog.configure(bg=BACKGROUND_COLOR)

        #windows size
        dialog_width = 800
        dialog_height = 700

        #get our centered position
        x_pos, y_pos = self.get_window_center_pos(self.screen_resolution[0], self.screen_resolution[1], dialog_width, dialog_height)
        self.youtube_download_dialog.geometry(str(dialog_width) + 'x' + str(dialog_height) + '+' + str(x_pos) + '+' + str(y_pos))

        self.youtube_download_dialog.minsize(dialog_width, dialog_height)

        #configure columns and rows
        #setup 10 columns
        for i in range(10):
            self.youtube_download_dialog.columnconfigure(index=i, minsize=dialog_width/10, weight=1)

        #setup 10 rows
        for i in range(10):
            self.youtube_download_dialog.rowconfigure(index=i, minsize=dialog_height/10, weight=1)

        #init GUI
        self.init_youtube_dowload_dialog_gui(self.youtube_download_dialog, self.style)

        #disables root window and puts this dialog to top view
        self.root_window.attributes('-disabled', True)
        self.youtube_download_dialog.focus_set()
        self.url_entry.focus_force()
        self.youtube_download_dialog.attributes('-topmost', True)
        self.youtube_download_dialog.update()
        self.youtube_download_dialog.attributes('-topmost', False)
        self.youtube_download_dialog.update()

        #capture close event
        self.youtube_download_dialog.protocol("WM_DELETE_WINDOW", self.exit_youtube_dowload_dialog)

        #stop our video if its playing
        self.youtube_download_dialog.after(100, self.stop_video)
    
    def init_youtube_dowload_dialog_gui(self, root, style) -> None:
        #col = 10, row = 10
        #top label

        self.path = ""

        download_label = tk.Label(root, background=BACKGROUND_COLOR, 
                                  text="Enter a YouTube URL, that you wish to download and press continue.")
        download_label.grid(row=0, column=0, rowspan=1, columnspan=10, sticky= 'sew')

        #create url entry
        self.url_var = tk.StringVar()
        self.url_entry = ttk.Entry(root, width=500, textvariable=self.url_var)
        self.url_entry.bind('<Return>',self.entry_pressed_enter)
        self.url_entry.grid(row=1, column=1, columnspan=8, sticky=tk.EW)

        #continue button
        self.continue_button = tk.Button(root,
            text="Continue",
            #font=("Arial", 12, "bold"),
            #bg="#2196F3",
            #fg="white",
            command=lambda: self.continue_youtube_dowload_dialog(self.url_var.get()))
        
        self.continue_button.grid(row=2, column=4, columnspan=2, sticky=tk.EW)

        #name of our video to download
        self.url_title_label = tk.Label(root, background=BACKGROUND_COLOR, 
                                  text="")
        self.url_title_label.grid(row=3, column=0, rowspan=1, columnspan=10, sticky= 'sew')

        #thumbnail label
        self.thumbnail_label = tk.Label(root, background=BACKGROUND_COLOR, 
                                  text="")
        self.thumbnail_label.grid(row=4, column=3, rowspan=4, columnspan=4, sticky= 'new')

        #author/description label

        self.url_author_description_label = tk.Label(root, background=BACKGROUND_COLOR, 
                                  text="")
        self.url_author_description_label.grid(row=7, column=0, rowspan=1, columnspan=10, sticky= "new")

        #download bar

        #cancel button
        self.cancel_button = tk.Button(root,
            text="Cancel",
            #font=("Arial", 12, "bold"),
            #bg="#2196F3",
            #fg="white",
            command=self.exit_youtube_dowload_dialog)
        
        self.cancel_button.grid(row=9, column=8, rowspan=1, columnspan=1, sticky= tk.EW)

        #cancel button
        self.download_button = tk.Button(root,
            text="Download",
            #font=("Arial", 12, "bold"),
            #bg="#2196F3",
            #fg="white",
            command= lambda: self.download_youtube_dowload_dialog(root, style))
        
        #self.download_button.grid(row=9, column=4, rowspan=1, columnspan=2, sticky= tk.EW)

    #handles when Enter(Return) is pressed on the URL Entry.
    def entry_pressed_enter(self, event) -> None:
        
        self.youtube_download_dialog.attributes('-disabled', True)
        if messagebox.askyesno('Continue and Download?', 'Do you wish to continue and download this URL?'):
            self.youtube_download_dialog.attributes('-disabled', False)
            self.youtube_download_dialog.focus_set()
            self.youtube_download_dialog.attributes('-topmost', True)
            self.youtube_download_dialog.update()
            self.youtube_download_dialog.attributes('-topmost', False)
            self.youtube_download_dialog.update()

            return self.continue_youtube_dowload_dialog(self.url_var.get())
        
        self.youtube_download_dialog.attributes('-disabled', False)
        self.youtube_download_dialog.focus_set()
        self.url_entry.focus_force()
        self.youtube_download_dialog.attributes('-topmost', True)
        self.youtube_download_dialog.update()
        self.youtube_download_dialog.attributes('-topmost', False)
        self.youtube_download_dialog.update()

    #Handles continue button for Entry URL. Will error check to make sure URL is good.
    def continue_youtube_dowload_dialog(self, url) -> None:
        print('continue')
        #url = url.rstrip()
        if len(url) == 0:
            self.youtube_download_dialog.attributes('-disabled', True)
            messagebox.showwarning('No URL!','Please enter a valid YouTube URL.')
            self.youtube_download_dialog.attributes('-disabled', False)
            self.youtube_download_dialog.focus_set()
            self.youtube_download_dialog.attributes('-topmost', True)
            self.youtube_download_dialog.update()
            self.youtube_download_dialog.attributes('-topmost', False)
            self.youtube_download_dialog.update()

            return
        
        #try and open a valid youtube url
        try:
            self.yt = YouTube(url)
        except:
            #invalid, so give warning and return
            self.youtube_download_dialog.attributes('-disabled', True)
            messagebox.showerror('Invalid URL!','Please enter a valid YouTube URL.')
            self.youtube_download_dialog.attributes('-disabled', False)
            self.youtube_download_dialog.focus_set()
            self.youtube_download_dialog.attributes('-topmost', True)
            self.youtube_download_dialog.update()
            self.youtube_download_dialog.attributes('-topmost', False)
            self.youtube_download_dialog.update()

            return

        #see if video is available
        if self.yt.check_availability() == None:
            return self.setup_data_youtube_dowload_dialog(self.yt)
        #video not available
        else:
            #invalid, so give warning and return
            self.youtube_download_dialog.attributes('-disabled', True)
            messagebox.showerror('Video Unavailable!','Please try again later.')
            self.youtube_download_dialog.attributes('-disabled', False)
            self.youtube_download_dialog.focus_set()
            self.youtube_download_dialog.attributes('-topmost', True)
            self.youtube_download_dialog.update()
            self.youtube_download_dialog.attributes('-topmost', False)
            self.youtube_download_dialog.update()

            return self.exit_youtube_dowload_dialog()

    #this sets up the rest of the youtube download dialog box. will give you video information and download options
    def setup_data_youtube_dowload_dialog(self, yt):
        
        print('we in')

        #disable continue button and entry
        self.continue_button['state'] = 'disabled'
        self.url_entry['state'] = 'disabled'

        #set title of video
        self.url_title_label.configure(text=yt.title)

        img = Image.open(requests.get(yt.thumbnail_url, stream=True).raw)  
        img = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
        self.update_image_label(img, self.thumbnail_label, 250)

        #set author and desc label
        author_desc = ""
        if not isinstance(yt.author, (type(None))):
            author_desc += "Author : " + yt.author + ", "

        if not isinstance(yt.publish_date, (type(None))):
            author_desc += "Published : " + str(yt.publish_date) + ", "

        if not isinstance(yt.description, (type(None))):
            author_desc += "Description : " + yt.description + ", "

        if not isinstance(yt.length, (type(None))):
            author_desc += "Length : " + "{0:.2f}".format(float(yt.length/60)) + " minutes, "

        if not isinstance(yt.views, (type(None))):
            author_desc += "Views : " + str(yt.views) + " "
        
        #author_desc = "Author : " + yt.author + "Description : " + yt.description
        self.url_author_description_label.configure(text=author_desc)

        self.streams = []
        #for s in self.yt.streams.all:
        for s in self.yt.streams:#.all():
            #add tuple of itag and resolution
            if s.is_progressive:
                self.streams.append((s.resolution, s.itag))

        #sort set
        self.streams = sorted(self.streams)

        if len(self.streams) == 0:
            #invalid, so give warning and return
            self.youtube_download_dialog.attributes('-disabled', True)
            messagebox.showerror('Video Resolution Error!','Not getting any resolutions for video! Please try again.')
            self.youtube_download_dialog.attributes('-disabled', False)
            self.youtube_download_dialog.focus_set()
            self.youtube_download_dialog.attributes('-topmost', True)
            self.youtube_download_dialog.update()
            self.youtube_download_dialog.attributes('-topmost', False)
            self.youtube_download_dialog.update()

            #exit dialog
            return self.exit_youtube_dowload_dialog()
        
        #option menu label
        option_menu_label = tk.Label(   
                                        self.youtube_download_dialog, 
                                        background=BACKGROUND_COLOR,
                                        foreground='red',
                                        text="Select a resolution, from option menu below :"
                                    )
        
        option_menu_label.grid(row=8, column=1, rowspan=1, columnspan=5, sticky= "w")



        #option menu
        self.option_menu_var = tk.StringVar()
        self.url_resolution_option_menu = tk.OptionMenu(self.youtube_download_dialog, self.option_menu_var, *self.streams)
        self.url_resolution_option_menu.grid(row=9, column=1, rowspan=1, columnspan=2, sticky= tk.EW)
        self.option_menu_var.set(self.streams[0])

        self.download_button.grid(row=9, column=4, rowspan=1, columnspan=2, sticky= tk.EW)
        self.youtube_download_dialog.update()
        
    #formats the videos thumbnail image to display
    def update_image_label(self, in_image, label, size):
        image = in_image.copy()
        #image = Image.open(image).resize((200, 150))

        #resize our image
        max_width = size
        scale_percent = max_width / image.shape[1]
        w = int(image.shape[1] * scale_percent)
        h = int(image.shape[0] * scale_percent)     

        dim = (w,h)

        image = cv2.resize(image, dim, interpolation = cv2.INTER_AREA)

        #now make sure height is under our max size
        if image.shape[0] > size:
            max_height = size
            scale_percent = max_height / image.shape[0]
            w = int(image.shape[1] * scale_percent)
            h = int(image.shape[0] * scale_percent)  

            dim = (w,h)

            image = cv2.resize(image, dim, interpolation = cv2.INTER_AREA) 

        #now format our image and add it to label
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(image)
        imgtk = ImageTk.PhotoImage(image=image)
        label.imgtk = imgtk
        label.configure(image=imgtk)

    #will close the youtube download dialog and play the video you downloaded
    def exit_andplay_youtube_dowload_dialog(self) -> None:
        
        #re-enable the main window
        self.root_window.attributes('-disabled', False)

        #destroy this window
        self.youtube_download_dialog.destroy()

        #set window to top most window and the focus
        self.root_window.attributes('-topmost', True)
        self.root_window.update()
        self.root_window.attributes('-topmost', False)
        self.root_window.update()

        return self.open_youtube_file_and_play()

    #opens a video file and plays it
    def open_youtube_file_and_play(self) -> None:
        #check file type
        media = self.instance.media_new(self.path)

        #if error when loading
        if isinstance(media, (type(None))):
            #disable dialog
            #self.root_window.attributes('-disabled', True)
            messagebox.showerror('Invalid File Type','Please check your file type and try again.')
            #enable dialog
            self.root_window.attributes('-disabled', False)
            self.root_window.focus_set()
            self.root_window.attributes('-topmost', True)
            self.root_window.update()
            self.root_window.attributes('-topmost', False)
            self.root_window.update() 
        else:
            self.stop_video()
            self.current_media_file = self.path
            self.playing_video = False
            #reset sound vol and bar to 100
            self.media_player_volume = 100
            self.sound_bar.set(100)
            self.play_video(False, 0)
            #enable dialog
            self.root_window.attributes('-disabled', False)
            self.root_window.focus_set()
            self.root_window.attributes('-topmost', True)
            self.root_window.update()
            self.root_window.attributes('-topmost', False)

            #makes it so window is selected, so we can do fullscreen after
            self.root_window.lift()
            self.root_window.focus_force()
            self.root_window.grab_set()
            self.root_window.grab_release()

            self.root_window.update()

    #handles the closing of the youtube download dialog
    def exit_youtube_dowload_dialog(self) -> None:
        #re-enable the main window
        self.root_window.attributes('-disabled', False)

        #destroy this window
        self.youtube_download_dialog.destroy()

        #set window to top most window and the focus
        self.root_window.attributes('-topmost', True)
        self.root_window.update()
        self.root_window.attributes('-topmost', False)
        self.root_window.update()

    #handles downloading the youtube video file
    def download_youtube_dowload_dialog(self, root, style) -> None:
        print("Downloading...")

        #disable download button
        self.download_button['state'] = 'disabled'
        self.url_resolution_option_menu['state'] = 'disabled'

        #add download progress bar
        self.download_progress_bar = ttk.Progressbar(root, 
                                       orient= tk.HORIZONTAL,
                                       mode='determinate',
                                       length=300)
        
        self.download_progress_bar.grid(row=8, column=5, rowspan=1, columnspan=4, sticky= tk.EW)

        #add progress bar label
        self.download_progress_bar_label = tk.Label(root, text=self.update_progress_label(), background=BACKGROUND_COLOR)
        self.download_progress_bar_label.grid(row=8, column=1, rowspan=1, columnspan=4, sticky= tk.EW)

        root.update()

        #start download with after or it locks up button and window
        root.after(500, self.start_downloading_youtube_dowload)

    #will start the download to update the progress of the download on the dialog
    def start_downloading_youtube_dowload(self):
        #start the download
        self.yt.register_on_progress_callback(self.on_progress)


        #get the var and reformat it from string to tuple
        stream_data = self.option_menu_var.get()
        stream_data = stream_data.replace('(', '')
        stream_data = stream_data.replace(')', '')
        stream_data = tuple(map(str, stream_data.split(', ')))

        #download by out itag
        download = self.yt.streams.get_by_itag(int(stream_data[1]))
        #download.default_filename

        print(os.path.join(DOWNLOAD_DIRECTORY, download.default_filename))
        #if file exists, remove it so we can download
        if file_exists(os.path.join(DOWNLOAD_DIRECTORY, download.default_filename)):
            os.remove(os.path.join(DOWNLOAD_DIRECTORY, download.default_filename))
        
        
        
        #for filename in os.listdir(DOWNLOAD_DIRECTORY):
        #    if os.path.isfile (os.path.join(data_dir, filename)):
        #        directories.append(os.path.join(data_dir, filename))
        time.sleep(.1)

        self.path = download.download(DOWNLOAD_DIRECTORY)
        print("path")
        print(self.path)

    #formats the download progress to display
    def update_progress_label(self):
        return "Current Progress: " + "{0:.2f}".format(self.download_progress_bar['value']) + "%"

    #updates download progress
    def on_progress(self, stream, chunk, bytes_remaining):
        #calculate download
        total_size = stream.filesize
        bytes_downloaded = total_size - bytes_remaining
        percentage_of_completion = bytes_downloaded / total_size * 100
        
        #if we still have more to download
        if self.download_progress_bar['value'] < 100:
            self.download_progress_bar['value'] = percentage_of_completion
            self.download_progress_bar_label['text'] = self.update_progress_label()
            self.youtube_download_dialog.update()
        
        #finished download
        if percentage_of_completion == 100:
            self.cancel_button['state'] = 'disabled'
            self.youtube_download_dialog.attributes('-disabled', True)
            
            answer = messagebox.askyesno('Download Success!','Download successful. Do you wish to play the video?')
            
            self.youtube_download_dialog.attributes('-disabled', False)
            self.youtube_download_dialog.focus_set()
            self.youtube_download_dialog.attributes('-topmost', True)
            self.youtube_download_dialog.update()
            self.youtube_download_dialog.attributes('-topmost', False)
            self.youtube_download_dialog.update()

            if answer:                
                return self.root_window.after(500, self.exit_andplay_youtube_dowload_dialog)
            else:
                return self.exit_youtube_dowload_dialog()
        
        print(percentage_of_completion)

    #opens file dialog to open media files
    def open_media_file(self) -> None:
        #disable dialog
        self.root_window.attributes('-disabled', True)

        #ask for file name
        file = fd.askopenfilename(
            title="Open Media File",
            initialdir=os.getcwd(),
            filetypes=[("Media Files", "*.mp4 *.avi")]
        )
        if file:
            #check file type
            media = self.instance.media_new(file)
            #media = self.instance.media_new('media1.mp4')

            print(type(media))

            #if error when loading
            if isinstance(media, (type(None))):
                #disable dialog
                #self.root_window.attributes('-disabled', True)
                messagebox.showerror('Invalid File Type','Please check your file type and try again.')
                #enable dialog
                self.root_window.attributes('-disabled', False)
                self.root_window.focus_set()
                self.root_window.attributes('-topmost', True)
                self.root_window.update()
                self.root_window.attributes('-topmost', False)
                self.root_window.update() 
            else:
                self.stop_video()
                self.current_media_file = file
                self.playing_video = False
                #reset sound vol and bar to 100
                self.media_player_volume = 100
                self.sound_bar.set(100)
                self.play_video(False, 0)
                #enable dialog
                self.root_window.attributes('-disabled', False)
                self.root_window.focus_set()
                self.root_window.attributes('-topmost', True)
                self.root_window.update()
                self.root_window.attributes('-topmost', False)

                #makes it so window is selected, so we can do fullscreen after
                self.root_window.lift()
                self.root_window.focus_force()
                self.root_window.grab_set()
                self.root_window.grab_release()

                self.root_window.update() 
                
        else:
            #enable dialog
            self.root_window.attributes('-disabled', False)
            self.root_window.focus_set()
            self.root_window.attributes('-topmost', True)
            self.root_window.update()
            self.root_window.attributes('-topmost', False)
            self.root_window.update()    

    def init_video_player(self):
        self.playing_video = False
        #options = "--vout mmal_vout, --verbose=0, --no-xlib"#, --key-toggle-fullscreen <f>"
        self.instance = vlc.Instance()#options)#,"--verbose=0","--no-xlib")
        self.media_player = self.instance.media_player_new()
        self.video_paused = False
        self.current_media_file = None
        self.media_player_volume = 100

    #call back for end of video file
    def get_end_callback(self, mediaplayer, playingvideo):
        def end_callback(event):
            #turn off playing
            self.playing_video = False
            #cancel bar callback
            self.root_window.after_cancel(self.root_after_id)

        return end_callback

    def play_video(self, setStartTime, startTime):
        #make sure we have a media file and not already playing
        if self.current_media_file and not self.playing_video:
            media = self.instance.media_new(self.current_media_file)
            
            self.media_player.set_media(media)
            self.media_player.set_hwnd(self.video_label.winfo_id())

            #setup event
            #self.media_events = self.media_player.event_manager()
            #self.media_events.event_attach(vlc.EventType.MediaPlayerEndReached, SongFinished)
            
            self.media_player.play()
            self.playing_video = True
            

            if setStartTime:
                self.media_player.set_time(startTime)

            event_manager = self.media_player.event_manager()
            event_manager.event_attach(vlc.EventType.MediaPlayerEndReached, self.get_end_callback(self.media_player, self.playing_video))
            #event_manager.event_attach(vlc.EventType. , self.doubleclick(self.media_player))

            #must sleep or it will not show correct time. has to play video first for it to work
            time.sleep(.2)
            self.media_player.audio_set_volume(self.media_player_volume)
            self.media_total_duration = self.media_player.get_length()
            self.time_label.config(text="00:00:00 / " + self.get_duration_str())
            
            #update progress bar
            self.update_video_progress(startTime, True)

            

            self.root_window.update()      

    #currently not used. there were issues with double clicking to fullscreen and exit fullscreen.
    #so we did not implement
    def doubleclick(self, mediaplayer):
        print("GOT IT")      

    def pause_video(self):
        if self.playing_video:
            if self.video_paused:
                self.media_player.play()
                self.video_paused = False
                self.pause_button.config(text="Pause")
            else:
                self.media_player.pause()
                self.video_paused = True
                self.pause_button.config(text="Resume")

    def stop_video(self):
        if self.playing_video:
            self.media_player.stop()
            self.playing_video = False
            #cancel bar callback
            self.root_window.after_cancel(self.root_after_id)
            time.sleep(.1)
        self.time_label.config(text="00:00:00 / " + self.get_duration_str())

    #fast forward and do it again
    def button_held_fast_forward_video(self, event):
        self.fast_forward_video()
        self.button_held_fastforward_id = self.root_window.after(100, lambda: self.button_held_fast_forward_video(None))

    #cancel our after call
    def button_release_fast_forward_video(self, event):
        self.root_window.after_cancel(self.button_held_fastforward_id)


    #rewind and do it again
    def button_held_rewind_video(self, event):
        self.rewind_video()
        self.button_held_rewind_id = self.root_window.after(100, lambda: self.button_held_rewind_video(None))

    #cancel our after call
    def button_release_rewind_video(self, event):
        self.root_window.after_cancel(self.button_held_rewind_id)

    def fast_forward_video(self):
        if self.playing_video:
            current_time = self.media_player.get_time() + 10000
            total_duration = self.media_player.get_length()

            #make sure we dont go past total time of video
            if current_time > total_duration:
                current_time = total_duration

            self.media_player.set_time(current_time)
            self.update_video_progress(current_time, False)

    def rewind_video(self):
        if self.playing_video:
            current_time = self.media_player.get_time() - 10000
            
            #make sure we dont go under 0 for time
            if current_time < 0 :
                current_time = 0

            self.media_player.set_time(current_time)
            self.update_video_progress(current_time, False)

    #called when we need our video progress to be updated
    def update_video_progress(self, sentTime, repeat):
        if self.playing_video:
            total_duration = self.media_player.get_length()

            #checks to see if we need to update progress bar from time sent in (0 means no)
            if sentTime == 0:
                current_time = self.media_player.get_time()
            else:
                current_time = sentTime
            
            progress_percentage = (current_time / total_duration) * 100
            self.progress_bar.set(progress_percentage)
            current_time_str = str(timedelta(milliseconds=current_time))[:-3]
            total_duration_str = str(timedelta(milliseconds=total_duration))[:-3]
            #current_time_str = str("{0:.2f}".format(timedelta(milliseconds=current_time))[:-3])
            #total_duration_str = str("{0:.2f}".format(timedelta(milliseconds=total_duration))[:-3])
            current_time_str=str(timedelta(milliseconds=current_time)).split('.', 2)[0]
            total_duration_str=str(timedelta(milliseconds=total_duration)).split('.', 2)[0]

            self.time_label.config(text=f"{current_time_str}/{total_duration_str}")
            #"{0:.2f}".format(
            
            self.root_window.update()
            
            #call again if we need to repeat
            if repeat:
                self.root_after_id = self.root_window.after(1000, lambda: self.update_video_progress(0, True))

    '''
        init_help_about_dialog :
        Used to init our about dialog
    '''
    def init_help_about_dialog(self) -> None:
        #create dialog
        self.help_about_dialog = tk.Toplevel()

        self.help_about_dialog.title('About App')
        self.help_about_dialog.attributes('-toolwindow', 1)
        self.help_about_dialog.resizable(width=False, height=False)
        self.help_about_dialog.configure(bg=BACKGROUND_COLOR)

        #windows size
        dialog_width = 500
        dialog_height = 400

        #get our centered position
        x_pos, y_pos = self.get_window_center_pos(self.screen_resolution[0], self.screen_resolution[1], dialog_width, dialog_height)
        self.help_about_dialog.geometry(str(dialog_width) + 'x' + str(dialog_height) + '+' + str(x_pos) + '+' + str(y_pos))

        #configure columns and rows
        #setup 8 columns
        for i in range(8):
            self.help_about_dialog.columnconfigure(index=i, minsize=dialog_width/8, weight=1)

        #setup 6 rows
        for i in range(6):
            self.help_about_dialog.rowconfigure(index=i, minsize=dialog_height/6, weight=1)

        self.init_help_about_dialog_GUI(self.help_about_dialog, self.style)

        #capture close event
        self.help_about_dialog.protocol("WM_DELETE_WINDOW", self.okay_help_about_dialog)

        #disables root window and puts to top about dialog
        self.root_window.attributes('-disabled', True)
        self.help_about_dialog.focus_set()
        self.help_about_dialog.attributes('-topmost', True)
        self.help_about_dialog.update()
        self.help_about_dialog.attributes('-topmost', False)
        self.help_about_dialog.update()

    '''
        init_help_about_dialog_GUI :
        Used to init help about dialogs GUI
    '''
    def init_help_about_dialog_GUI(self, root, style) -> None:
        #label1 description
        dialog_description_label1 = tk.Label(root, background=BACKGROUND_COLOR)#, style="design.TLabel")
        dialog_description_label1.grid(row=1, column=1, rowspan=1, columnspan=6, sticky=tk.W)#, rowspan=6, sticky= tk.N)
        dialog_description_label1.config(text='Beta App Version : ...', anchor='center')

        #label2 description
        dialog_description_label2 = tk.Label(root, background=BACKGROUND_COLOR)#, style="design.TLabel")
        dialog_description_label2.grid(row=2, column=1, rowspan=1, columnspan=6, sticky=tk.W)#, rowspan=6, sticky= tk.N)
        dialog_description_label2.config(text='Date Created : 2/2024', anchor='center')

        #label3 description
        dialog_description_label3 = tk.Label(root, background=BACKGROUND_COLOR)#, style="design.TLabel")
        dialog_description_label3.grid(row=3, column=1, rowspan=1, columnspan=6, sticky=tk.W)#, rowspan=6, sticky= tk.N)
        dialog_description_label3.config(text='Created by : Christian Merriman', anchor='center')

        #label3 description
        text = 'About : This is a simple app to watch videos and download videos from YouTube, with a YouTube url'
        numberofunits = len(text)
        dialog_description_label4 = tk.Label(root, background=BACKGROUND_COLOR)#, style="design.TLabel")
        dialog_description_label4.grid(row=4, column=1, rowspan=1, columnspan=6, sticky=tk.W)#, rowspan=6, sticky= tk.N)
        dialog_description_label4.config(text='About : This is a simple app to watch videos and\n download videos from YouTube, with a YouTube url.', 
                                         anchor='center',
                                         wraplength=500)

        #create our Okay Button
        okay_button = tk.Button(root, 
                                text="Okay",
                                font=("Arial", 12, "bold"),
                                bg="AntiqueWhite",
                                fg="RoyalBlue2",
                                activebackground='AntiqueWhite2',
                                activeforeground='RoyalBlue4',
                                command=self.okay_help_about_dialog)#, style="ButtonDesign1.Toolbutton")
        
        okay_button.grid(row=5, column=6, rowspan=1, columnspan=2, sticky=tk.NSEW, padx=10, pady=10)

    '''
        okay_help_about_dialog :
        This will close the about dialog, when pressed. Goes back to root window.
    '''
    def okay_help_about_dialog(self) -> None:
        #re-enable the main window
        self.root_window.attributes('-disabled', False)

        #destroy this window
        self.help_about_dialog.destroy()

        #set window to top most window and the focus
        self.root_window.attributes('-topmost', True)
        self.root_window.update()
        self.root_window.attributes('-topmost', False)
        self.root_window.update()


    def start(self) -> None:
        self.video_label.config(text='', anchor='center')
        self.root_window.mainloop()

    def exit(self):
        self.root_window.destroy()


if __name__ == "__main__":
    app = YouDownload()
    app.start()    