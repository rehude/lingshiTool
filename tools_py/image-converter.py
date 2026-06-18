import io

from flask import request, send_file
from PIL import Image


def register(app):
    @app.route('/convert-image', methods=['POST'])
    def convert_image():
        if 'image' not in request.files:
            return "No image uploaded", 400
        file = request.files['image']
        if file.filename == '':
            return "No selected file", 400
        try:
            img = Image.open(file.stream)
            if img.mode == 'RGBA':
                img = img.convert('RGB')
            pdf_io = io.BytesIO()
            img.save(pdf_io, 'PDF', resolution=100.0)
            pdf_io.seek(0)
            return send_file(
                pdf_io,
                mimetype='application/pdf',
                as_attachment=True,
                download_name='converted.pdf',
            )
        except Exception as e:
            return str(e), 500
