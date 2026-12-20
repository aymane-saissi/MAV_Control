# Running Aeris

See the [README at the top of the repository](../README.md) for what this
is. This page is about getting it to run.

## Python environment

Python 3.10 or later.

    pip install --upgrade pip
    pip install numpy scipy matplotlib pyqtgraph pyqt6 pyopengl pynput pillow pytest

`ffmpeg` is needed only to record videos; `opencv-python` only for the
book-chapter video writer (`viewers/video_writer.py`).

A virtual environment keeps this apart from the rest of your system:

    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate

If the plot windows misbehave on a machine that also has ROS installed,
remove the system PyQt6 (`sudo apt autoremove pyqt6*`) and install it again
with pip inside the virtual environment.

## Running things

All commands are given from this folder.

    python launch_files/chapNN/mavsim_chapNN.py       # a chapter's demonstration; settings at the top of the file
    python tools/test_<something>.py                  # a chapter's test; named in its instructions file
    python -m pytest -q tests                         # the regression tests and the standing verdicts

Each `launch_files/chapNN/instructions_chapNN.txt` says what the chapter
is, how to run its demonstration and its test, what it found, and its
limits. `launch_files/ROADMAP.txt` lists every chapter.

## Without a display

The 3D demonstrations need one. On a server:

    xvfb-run -a python launch_files/chapNN/record_chapNN_video.py out.mp4

The matplotlib demonstrations run with `MPLBACKEND=Agg` if you only want
to check that they work.

## Long runs

Some tests run the spray model hundreds of times and take from twenty
minutes to two hours on four cores. They save each run as they go, so an
interrupted test picks up where it stopped. Their results are already in
the repository; you do not need to rerun them to use the fast models or
the job report.
