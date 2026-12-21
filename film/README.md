# The Roads Beneath the Amazon

The 3000 Year Mind pilot uses 13 chapters of eight lines each. The English script in amazon.txt is editorial copy. Each scene specifies the drawing, short label and spoken words. Changing the topic also requires revising the custom drawings, source credits, titles and footage selections.

Run **Record documentary chapters** on main. Its four jobs produce voice tracks. **Documentary studio** renders the chapters and **Documentary master** packages the MP4, English SRT, title frame and description with source links. For retries use the preceding successful run ID in the corresponding manual workflow within three days. Use matching revisions. Download Amazon-master before it expires. Public repository artifacts may be accessible to signed-in GitHub users.

To assemble locally, extract all four chapters-* archives into film, install FFmpeg with ffprobe, Pillow and NumPy, then run python finish.py and bash check.sh from film. The checks validate audio sample counts, durations, frames, streams, black frames, identical frames held for two seconds and silence of at least a second. Captions subdivide the recorded lines proportionally. Review pronunciation and timing before publishing.

This pipeline runs on standard public Linux runners. It uses no channel credentials, sends no messages and publishes no videos.
