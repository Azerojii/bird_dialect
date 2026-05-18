"""app.py

Gradio interface for the bird dialect classifier.
Upload or record sparrow audio -> get dialect prediction with
spectrogram, confidence chart, and an interactive map.
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import librosa.display
import gradio as gr

from config import DIALECT_REGIONS, CLASS_NAMES, SAMPLE_RATE, FMIN, FMAX, HOP_LENGTH
from src.predict import predict


def create_spectrogram_plot(spectrogram):
    """Render the mel spectrogram as a matplotlib figure for display."""
    fig, ax = plt.subplots(figsize=(10, 4))
    img = librosa.display.specshow(
        spectrogram,
        sr=SAMPLE_RATE, hop_length=HOP_LENGTH,
        x_axis="time", y_axis="mel",
        fmin=FMIN, fmax=FMAX,
        cmap="magma", ax=ax,
    )
    fig.colorbar(img, ax=ax, format="%+2.0f dB")
    ax.set_title("mel spectrogram")
    plt.tight_layout()
    return fig


def create_probability_bar_chart(all_probabilities):
    """Horizontal bar chart of dialect probabilities, colored by region."""
    sorted_items = sorted(all_probabilities.items(), key=lambda x: x[1], reverse=True)
    names = [item[0] for item in sorted_items]
    probs = [item[1] for item in sorted_items]
    colors = [DIALECT_REGIONS[name]["color"] for name in names]

    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.barh(names, probs, color=colors)
    ax.set_xlim(0, 1)
    ax.set_xlabel("probability")
    ax.set_title("dialect confidence")
    ax.invert_yaxis()

    for bar, prob in zip(bars, probs):
        ax.text(
            bar.get_width() + 0.02, bar.get_y() + bar.get_height() / 2,
            f"{prob:.1%}", va="center", fontsize=10,
        )

    plt.tight_layout()
    return fig


def create_map_html(predicted_region, all_probabilities):
    """Build a Leaflet.js map with circle markers scaled by probability."""
    center = DIALECT_REGIONS[predicted_region]["center"]

    markers_js = ""
    for name, info in DIALECT_REGIONS.items():
        lat, lon = info["center"]
        prob = all_probabilities.get(name, 0)
        radius = max(8, prob * 50)
        weight = 4 if name == predicted_region else 1
        color = info["color"]

        markers_js += f"""
        L.circleMarker([{lat}, {lon}], {{
            radius: {radius},
            color: '{color}',
            weight: {weight},
            fillColor: '{color}',
            fillOpacity: 0.5,
        }}).addTo(map).bindPopup('<b>{name}</b><br>{prob:.1%}');
        """

    html = f"""
    <div id="map" style="height: 400px; width: 100%; border-radius: 8px;"></div>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script>
        var map = L.map('map').setView([{center[0]}, {center[1]}], 5);
        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
            attribution: '&copy; OpenStreetMap contributors'
        }}).addTo(map);
        {markers_js}
    </script>
    """
    return html


def process_audio(audio_path):
    """Main callback wired to the Gradio submit button."""
    if audio_path is None:
        return None, None, "", "please upload or record an audio file first"

    try:
        result = predict(audio_path)
    except FileNotFoundError as e:
        return None, None, "", f"error: {e}"
    except ValueError as e:
        return None, None, "", f"error: {e}"
    except Exception as e:
        return None, None, "", f"something went wrong: {e}"

    spec_fig = create_spectrogram_plot(result["spectrogram"])
    bar_fig = create_probability_bar_chart(result["all_probabilities"])
    map_html = create_map_html(result["predicted_region"], result["all_probabilities"])

    text = (
        f"### predicted dialect: **{result['predicted_region']}**\n\n"
        f"confidence: **{result['confidence']:.1%}**"
    )

    return spec_fig, bar_fig, map_html, text


def create_app():
    """Wire up the Gradio Blocks interface."""
    with gr.Blocks(title="Bird Dialect Atlas", theme=gr.themes.Soft()) as demo:
        gr.Markdown(
            "# Bird Dialect Atlas\n"
            "Upload a white-crowned sparrow song and find out which regional dialect it belongs to."
        )

        with gr.Row():
            with gr.Column(scale=1):
                audio_input = gr.Audio(
                    label="sparrow recording",
                    type="filepath",
                    sources=["upload", "microphone"],
                )
                submit_btn = gr.Button("analyze", variant="primary")
                result_text = gr.Markdown(label="result")

            with gr.Column(scale=2):
                with gr.Tabs():
                    with gr.Tab("spectrogram"):
                        spec_plot = gr.Plot(label="mel spectrogram")
                    with gr.Tab("confidence"):
                        bar_plot = gr.Plot(label="dialect probabilities")
                    with gr.Tab("map"):
                        map_output = gr.HTML(label="dialect map")

        submit_btn.click(
            fn=process_audio,
            inputs=[audio_input],
            outputs=[spec_plot, bar_plot, map_output, result_text],
        )

    return demo


if __name__ == "__main__":
    demo = create_app()
    demo.launch(server_name="0.0.0.0", server_port=7860)
