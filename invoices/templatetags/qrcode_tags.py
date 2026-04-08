import qrcode
from io import BytesIO
import base64
from django import template

register = template.Library()


@register.simple_tag
def generate_payment_qr(upi_id, name="", amount=""):
    """
    Generate UPI payment QR code that customers can scan
    
    UPI format: upi://pay?pa=UPI_ID&pn=NAME&am=AMOUNT&tn=Invoice
    
    Example: upi://pay?pa=akhtar@okhdfcbank&pn=Shoaib%20Akhtar
    """
    if not upi_id:
        return ""
    
    try:
        # Build UPI payment string
        upi_string = f"upi://pay?pa={upi_id}"
        
        if name:
            # URL encode name
            name_encoded = name.replace(' ', '%20').replace('&', '%26')
            upi_string += f"&pn={name_encoded}"
        
        if amount:
            upi_string += f"&am={amount}"
        
        upi_string += "&tn=Invoice%20Payment"
        
        # Generate QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=6,
            border=2,
        )
        qr.add_data(upi_string)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return img_str
    except Exception as e:
        print(f"UPI QR Code Error: {str(e)}")
        return ""


@register.simple_tag
def generate_qr_code(text, size=5):
    """
    Generate a QR code from text and return as base64 encoded image
    
    Parameters:
    - text: The text/data to encode
    - size: Box size for QR code (default 5)
    
    Returns: Base64 encoded PNG image string
    """
    if not text:
        return ""
    
    try:
        # Create QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=size,
            border=2,
        )
        qr.add_data(text)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return img_str
    except Exception as e:
        print(f"QR Code Error: {str(e)}")
        return ""

