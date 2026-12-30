"""Simultaneous WebM VP8 + Opus from a PNG and WAV. Offline Linux test only."""
import os
import subprocess
import threading
from studio.documents import run


def roundtrip(png,wav):
    # Keep both inputs off disk and out of argv.
    readfd,writefd=os.pipe()
    def feed_video():
        with os.fdopen(writefd,"wb",buffering=0) as writer:
            try:
                for _ in range(15):
                    pending=memoryview(png)
                    while pending:
                        pending=pending[writer.write(pending):]
            except BrokenPipeError:
                return
    worker=threading.Thread(target=feed_video,daemon=True)
    args=["ffmpeg","-v","error","-f","image2pipe","-framerate","5","-c:v","png",
          "-i","pipe:"+str(readfd),"-i","pipe:0","-map","0:v:0","-map","1:a:0",
          "-vf","pad=ceil(iw/2)*2:ceil(ih/2)*2","-pix_fmt","yuv420p",
          "-c:v","libvpx","-deadline","realtime","-threads","1","-b:v","1100k",
          "-c:a","libopus","-b:a","32k","-ac","1","-ar","48000","-shortest","-f","webm","pipe:1"]
    worker.start()
    try:
        combined=subprocess.run(args,input=wav,pass_fds=(readfd,),capture_output=True,timeout=25,check=True).stdout
    finally:
        os.close(readfd)
        worker.join(timeout=3)
    if worker.is_alive():
        raise ValueError("Video pipe did not close")
    decode=["ffmpeg","-v","error","-i","pipe:0"]
    jpeg=run([*decode,"-map","0:v:0","-frames:v","1","-q:v","2","-f","mjpeg","pipe:1"],combined)
    pcm=run([*decode,"-map","0:a:0","-ac","1","-ar","48000","-f","f32le","pipe:1"],combined)
    return jpeg,pcm
