from PIL import Image, ImageDraw
import os

def create_simple_avatar():
    # Create directories
    os.makedirs('app/static/images/avatars', exist_ok=True)
    
    # Create a simple colored square as placeholder
    img = Image.new('RGB', (100, 100), color='lightgray')
    draw = ImageDraw.Draw(img)
    
    # Add a simple border
    draw.rectangle([0, 0, 99, 99], outline='darkgray', width=2)
    
    # Save as PNG
    img.save('app/static/images/avatars/default_avatar.png')
    print("✅ Created default avatar image")

if __name__ == '__main__':
    create_simple_avatar()if __name__ == '__main__': 
    create_simple_avatar() 
