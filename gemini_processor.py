import os
import json
import google.generativeai as genai
from PIL import Image, ImageDraw, ImageFont
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def generate_schematic_data(satellite_image_path):
    """
    Sends the satellite image to the Gemini API with the definitive, most detailed prompt
    to get data for a clean, professional schematic diagram.
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("Error: GOOGLE_API_KEY not found.")
        return None

    genai.configure(api_key=api_key)

    try:
        satellite_img = Image.open(satellite_image_path)
    except FileNotFoundError:
        print(f"Error: Satellite image file not found at '{satellite_image_path}'")
        return None

    print("Sending image to Gemini for definitive schematic generation...")
    
    # Using the correct, working model name
    model = genai.GenerativeModel('gemini-2.5-pro')

    image_width, image_height = satellite_img.size
    
    # --- THE DEFINITIVE, COMBINED PROMPT ---
    prompt = f"""
    You are an expert event cartographer and safety planner. Your task is to analyze the attached satellite image ({image_width}x{image_height} pixels) and generate a professional, optimized event operations plan.

    **CRITICAL OUTPUT REQUIREMENTS:**
    1.  **GENERATE A NEW SCHEMATIC:** Your output data is for drawing on a clean, white background. The style should be minimalist and clear, like a professional architectural site plan.
    2.  **CREATE SEPARATE ZONES WITH CORRIDORS:** Divide the main event space into distinct "event_zones" separated by "walking_paths" that act as corridors. A person must be able to get from an entrance to any zone without passing through another zone.
    3.  **CONSIDER EVENT PHASES:** Your planning must account for the three phases of crowd movement: smooth **ingress** (arrival), managed **static** distribution (during the event), and rapid, safe **egress** (departure/emergency).
    4.  **ENSURE LABEL VISIBILITY:** All points of interest and their labels must be spaced out sufficiently to prevent overlapping text and ensure the diagram is clean and readable.

    **JSON RESPONSE FORMAT:**
    Provide your response ONLY in valid JSON format, scaled for a 1200x1200 pixel canvas. The JSON object must have these exact twelve top-level keys:
    "event_zones", "road_network", "parking_areas", "walking_paths", "entry_points", "exit_points", "stage_placement", "amenities", "security_points", "emergency_access_routes", "bottlenecks", "safety_heatmap".

    **DETAILED REQUIREMENTS FOR EACH KEY:**
    1.  "event_zones": (list of objects)
        * Purpose: Divide the main field into distinct zones to manage crowd distribution.
        * Structure: Each object must have a "label" (e.g., "Zone A"), a "polygon", and a "suggested_capacity_sqm".

    2.  "road_network": (list of objects)
        * Purpose: Identify all external roads relevant to venue access.
        * Structure: Each object must have a "label" and a "path".

    3.  "parking_areas": (list of objects)
        * Purpose: Identify optimal locations for attendee parking.
        * Structure: Each object must have a "label" and a "polygon".

    4.  "walking_paths": (list of objects)
        * Purpose: Design the essential pedestrian corridors connecting all key areas. **If a path is a primary route for entering or exiting, include "Entry" or "Exit" in its label so it can be colored differently.**
        * Structure: Each object must have a "label" (e.g., "Main Entry Corridor") and a "path".

    5.  "entry_points": (list of objects)
        * Purpose: Propose the most efficient entry points for smooth ingress.
        * Structure: Each object must have a "label", a "point", and a "connected_to" (list of strings).

    6.  "exit_points": (list of objects)
        * Purpose: Propose the most effective exit points for rapid, safe egress.
        * Structure: Each object must have a "label", a "point", and a "connected_to" (list of strings).

    7.  "stage_placement": (object, or null)
        * Purpose: Suggest an optimal stage location.
        * Structure: Must contain a "label", "polygon", and an "orientation".

    8.  "amenities": (list of objects)
        * Purpose: Strategically place critical amenities.
        * Structure: Each object must have a "label", a "type" (enum: "Restrooms", "Food & Beverage", "First Aid"), and a "polygon" or "point".
        * **CRITICAL INSTRUCTION: All amenities (First Aid, Food & Beverage, and Restrooms) MUST be grouped together in a consolidated amenities hub. This hub MUST be placed OUTSIDE of the main event_zones, for example, beyond a primary walking corridor but still easily accessible.**

    9.  "security_points": (list of objects)
        * Purpose: Position security posts or patrol zones at strategic locations (entrances, corners, etc.).
        * Structure: Each object must have a "label", a "type" (enum: "Post", "Patrol Zone"), and a "point" (for a Post) or "polygon" (for a Patrol Zone).

    10. "emergency_access_routes": (list of objects)
        * Purpose: Define a clear, unobstructed path for emergency vehicles.
        * Structure: Each object must have a "label" and a "path".

    11. "bottlenecks": (list of objects)
        * Purpose: Identify potential high-traffic choke points. **Focus on physical choke points like narrow gates and sharp turns, not general high-density areas like the space in front of the stage.**
        * Structure: Each object must have a "label", a "point" or "polygon", and a "severity" (enum: "High", "Medium", "Low").

    12. "safety_heatmap": (list of objects)
        * Purpose: Identify broad areas with predicted crowd density/risk levels.
        * Structure: Each object must have a "label", a "polygon", and a "risk_level" (enum: "Red", "Yellow", "Green").
        * **Instruction: The heatmap polygons should ONLY cover the main event zones and walking paths, not the entire canvas.**
    """

    try:
        response = model.generate_content([prompt, satellite_img])
        
        json_text = response.text.strip().replace("```json", "").replace("```", "")
        layout_data = json.loads(json_text)
        return layout_data
        
    except Exception as e:
        print(f"\n--- An error occurred: {type(e).__name__}: {e} ---")
        if 'response' in locals() and hasattr(response, 'text'):
            print("\n--- Raw Gemini Response (for debugging) ---\n", response.text)
        return None

def create_schematic_diagram(layout_data, output_image_path="schematic_layout.png"):
    """
    Draws a clean schematic diagram on a new white canvas based on the layout data.
    """
    canvas_size = (1200, 1200)
    img = Image.new('RGB', canvas_size, color = 'white')
    draw = ImageDraw.Draw(img, 'RGBA')
    
    try:
        font = ImageFont.truetype("arial.ttf", 24)
        label_font = ImageFont.truetype("arialbd.ttf", 36)
    except IOError:
        font = ImageFont.load_default()
        label_font = ImageFont.load_default()
        print("Warning: Arial font not found, using default font.")

    # --- FINALIZED COLOR PALETTE ---
    COLORS = {
        "zone_fill": (220, 230, 240, 255),
        "zone_outline": (80, 100, 120, 255),
        "security_fill": (139, 69, 19, 90), # Brown, semi-transparent
        "road_fill": (180, 180, 180, 255),
        "parking_fill": (240, 240, 240, 255),
        "amenity_fill": (250, 245, 220, 255),
        "path_default": (200, 200, 200, 255), # Default path color
        "path_entry": (0, 100, 255, 255), # Blue for entry paths
        "path_exit": (128, 0, 128, 255), # Purple for exit paths
        "emergency_path": (255, 100, 100, 255), # Light Red
        "entry_point": (30, 180, 30, 255),
        "exit_point": (220, 30, 30, 255),
        "stage_fill": (50, 50, 50, 255),
        "risk_Red": (255, 0, 0, 80),
        "risk_Yellow": (255, 255, 0, 80),
        "risk_Green": (0, 255, 0, 80),
        "bottleneck_High_outline": (255, 0, 0, 255),
        "text_dark": (0, 0, 0, 255),
        "text_light": (255, 255, 255, 255)
    }
    
    # Draw background elements first
    if layout_data.get("safety_heatmap"):
        for item in layout_data["safety_heatmap"]:
            if item.get("polygon") and item.get("risk_level"):
                color = COLORS.get(f"risk_{item['risk_level']}")
                draw.polygon([tuple(p) for p in item["polygon"]], fill=color)

    # Draw areas
    for key in ["road_network", "parking_areas", "security_points", "event_zones", "stage_placement", "amenities"]:
        if layout_data.get(key):
            items = layout_data[key] if isinstance(layout_data[key], list) else [layout_data[key]]
            for item in items:
                if item and item.get("polygon"):
                    fill_key = key.split('_')[0]
                    fill_color = COLORS.get(f"{fill_key}_fill", (0,0,0,0))
                    outline_color = COLORS.get(f"{fill_key}_outline", fill_color)
                    draw.polygon([tuple(p) for p in item["polygon"]], fill=fill_color, outline=outline_color, width=2)
    
    # Draw paths with color coding
    for key in ["walking_paths", "emergency_access_routes"]:
         if layout_data.get(key):
            for item in layout_data[key]:
                if item.get("path"):
                    color = COLORS["path_default"]
                    if "entry" in item.get("label", "").lower():
                        color = COLORS["path_entry"]
                    elif "exit" in item.get("label", "").lower():
                        color = COLORS["path_exit"]
                    elif "emergency" in key:
                         color = COLORS["emergency_path"]
                    draw.line([tuple(p) for p in item["path"]], fill=color, width=12, joint="curved")

    # Draw labels and points on top
    for key in ["event_zones", "stage_placement", "entry_points", "exit_points", "amenities", "security_points", "bottlenecks"]:
         if layout_data.get(key):
            items = layout_data[key] if isinstance(layout_data[key], list) else [layout_data[key]]
            for item in items:
                coords = item.get("point") or item.get("polygon")
                if not item or not coords: continue

                center_x, center_y = 0, 0
                if item.get("polygon"):
                    x_coords = [p[0] for p in coords]; y_coords = [p[1] for p in coords]
                    center_x, center_y = sum(x_coords) / len(x_coords), sum(y_coords) / len(y_coords)
                else: # It's a point
                    center_x, center_y = coords

                if "entry" in key:
                    draw.circle((center_x, center_y), 15, fill=COLORS["entry_point"])
                    draw.text((center_x, center_y + 25), item["label"], font=font, anchor="ma", fill=COLORS["text_dark"])
                elif "exit" in key:
                    draw.rectangle([(center_x-12, center_y-12), (center_x+12, center_y+12)], fill=COLORS["exit_point"])
                    draw.text((center_x, center_y + 25), item["label"], font=font, anchor="ma", fill=COLORS["text_dark"])
                elif "bottleneck" in key and item.get("severity") == "High":
                    draw.line(coords if item.get("polygon") else [(center_x-30, center_y-30), (center_x+30, center_y+30)], fill=COLORS["bottleneck_High_outline"], width=5)
                    draw.line(coords if item.get("polygon") else [(center_x+30, center_y-30), (center_x-30, center_y+30)], fill=COLORS["bottleneck_High_outline"], width=5)
                elif "zone" in key or "stage" in key:
                     draw.text((center_x, center_y), item["label"], font=label_font, anchor="mm", fill=COLORS["text_dark"])
                elif "amenity" in key or "security" in key:
                     draw.text((center_x, center_y), item["label"], font=font, anchor="mm", fill=COLORS["text_dark"])

    img.save(output_image_path)
    print(f"\n--- Schematic diagram saved to '{output_image_path}' ---")


if __name__ == "__main__":
    satellite_file = "image_to_process.jpg"
    output_file = "schematic_layout.png"

    data = generate_schematic_data(satellite_file)

    if data:
        print("\n--- Successfully Parsed Schematic Layout Data ---")
        print(json.dumps(data, indent=2))
        print("\n------------------------------------")
        
        create_schematic_diagram(data, output_file)
        print(f"Visualization complete. Check your project folder for '{output_file}'.")
    else:
        print("\nFailed to get schematic layout data. No diagram generated.")