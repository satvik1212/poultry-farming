"""
QR Code Generation and Tracking Utilities
utils/qr_generator.py & apps/supply_chain/views.py
"""

import qrcode
import io
import base64
from PIL import Image, ImageDraw, ImageFont
from django.conf import settings
from django.urls import reverse
import json


# ============================================
# QR CODE GENERATION
# ============================================

class BatchQRCodeGenerator:
    """Generate QR codes for batch traceability"""
    
    def __init__(self, batch):
        self.batch = batch
        self.base_url = settings.SITE_URL  # e.g., 'https://yourdomain.com'
    
    def generate_qr_code(self, size=300, with_logo=True):
        """
        Generate QR code for batch with optional logo overlay
        Returns: PIL Image object
        """
        # Create tracking URL
        tracking_url = f"{self.base_url}/track/{self.batch.id}"
        
        # QR code configuration
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,  # High error correction for logo overlay
            box_size=10,
            border=4,
        )
        
        # Add data
        qr_data = {
            'batch_id': str(self.batch.id),
            'batch_number': self.batch.batch_number,
            'blockchain_id': self.batch.blockchain_id,
            'farm': self.batch.farm.farm_name,
            'url': tracking_url
        }
        
        qr.add_data(json.dumps(qr_data))
        qr.make(fit=True)
        
        # Create QR code image
        img = qr.make_image(fill_color="black", back_color="white")
        img = img.convert('RGB')
        img = img.resize((size, size))
        
        # Add logo if requested
        if with_logo:
            img = self._add_logo_to_qr(img)
        
        # Add batch info text
        img = self._add_batch_info(img)
        
        return img
    
    def _add_logo_to_qr(self, qr_img, logo_size_ratio=0.2):
        """Add logo to center of QR code"""
        logo_path = f"{settings.STATIC_ROOT}/images/logo.png"
        
        try:
            logo = Image.open(logo_path)
            
            # Calculate logo size
            qr_width, qr_height = qr_img.size
            logo_size = int(qr_width * logo_size_ratio)
            
            # Resize logo
            logo = logo.resize((logo_size, logo_size), Image.LANCZOS)
            
            # Create white background for logo
            logo_bg = Image.new('RGB', (logo_size, logo_size), 'white')
            
            # Calculate position
            logo_pos = ((qr_width - logo_size) // 2, (qr_height - logo_size) // 2)
            
            # Paste logo background then logo
            qr_img.paste(logo_bg, logo_pos)
            qr_img.paste(logo, logo_pos, mask=logo if logo.mode == 'RGBA' else None)
            
        except Exception as e:
            print(f"Logo not added: {e}")
        
        return qr_img
    
    def _add_batch_info(self, qr_img):
        """Add batch information below QR code"""
        # Create new image with space for text
        qr_width, qr_height = qr_img.size
        new_height = qr_height + 100
        
        new_img = Image.new('RGB', (qr_width, new_height), 'white')
        new_img.paste(qr_img, (0, 0))
        
        # Add text
        draw = ImageDraw.Draw(new_img)
        
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
            font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
        except:
            font = ImageFont.load_default()
            font_small = font
        
        # Batch number
        text1 = f"Batch: {self.batch.batch_number}"
        text1_bbox = draw.textbbox((0, 0), text1, font=font)
        text1_width = text1_bbox[2] - text1_bbox[0]
        draw.text(((qr_width - text1_width) // 2, qr_height + 10), text1, fill='black', font=font)
        
        # Farm name
        text2 = f"Farm: {self.batch.farm.farm_name}"
        text2_bbox = draw.textbbox((0, 0), text2, font=font_small)
        text2_width = text2_bbox[2] - text2_bbox[0]
        draw.text(((qr_width - text2_width) // 2, qr_height + 35), text2, fill='black', font=font_small)
        
        # Blockchain ID
        if self.batch.blockchain_id:
            text3 = f"Blockchain ID: {self.batch.blockchain_id}"
            text3_bbox = draw.textbbox((0, 0), text3, font=font_small)
            text3_width = text3_bbox[2] - text3_bbox[0]
            draw.text(((qr_width - text3_width) // 2, qr_height + 55), text3, fill='gray', font=font_small)
        
        return new_img
    
    def get_base64_image(self):
        """Get QR code as base64 string for embedding in HTML"""
        img = self.generate_qr_code()
        
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        
        img_base64 = base64.b64encode(buffer.getvalue()).decode()
        return f"data:image/png;base64,{img_base64}"
    
    def save_to_file(self, filepath):
        """Save QR code to file"""
        img = self.generate_qr_code()
        img.save(filepath, 'PNG')
        return filepath
