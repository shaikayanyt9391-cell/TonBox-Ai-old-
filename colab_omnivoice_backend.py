# FREE own backend: Google Colab -> Runtime > Change runtime type > T4 GPU, then run these 2 cells.
# CELL 1:
#   !pip -q install omnivoice gradio
# CELL 2:
#   !omnivoice-demo --share
# Copy the printed https://xxxx.gradio.live URL. In Render set:  OMNIVOICE_SPACE = that URL
# (keep Colab tab open; URL changes every session)
