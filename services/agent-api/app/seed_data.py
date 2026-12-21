"""Seed demo tenant: Afton Fitness (gym equipment store).

IMPORTANT: every product, price and stock number below is DEMO DATA invented
for this portfolio project. It is not a real price list.
"""
import json

PRODUCTS = [
    {"id": "demo-treadmill-bt570", "name": "BT570 Motorised Treadmill (Demo)", "category": "treadmill",
     "description": "Home treadmill with incline, cushioned deck and foldable frame. Demo catalogue entry.",
     "price_inr": 54999, "stock": 6, "specs": {"motor_hp": 2.5, "max_user_kg": 110, "incline": "auto 0-12%", "belt_mm": "450x1250"}},
    {"id": "demo-treadmill-bt320", "name": "BT320 Compact Treadmill (Demo)", "category": "treadmill",
     "description": "Compact walking and light-jogging treadmill for small rooms. Demo catalogue entry.",
     "price_inr": 32999, "stock": 11, "specs": {"motor_hp": 1.75, "max_user_kg": 90, "incline": "manual", "belt_mm": "400x1100"}},
    {"id": "demo-bike-spin-x2", "name": "Spin X2 Exercise Bike (Demo)", "category": "bike",
     "description": "Magnetic-resistance spin bike with tablet holder. Demo catalogue entry.",
     "price_inr": 18999, "stock": 14, "specs": {"resistance": "magnetic 16 levels", "max_user_kg": 120}},
    {"id": "demo-rower-r7", "name": "R7 Magnetic Rower (Demo)", "category": "rower",
     "description": "Foldable magnetic rowing machine for full-body cardio. Demo catalogue entry.",
     "price_inr": 27999, "stock": 4, "specs": {"resistance": "magnetic", "max_user_kg": 130}},
    {"id": "demo-dumbbell-set-24", "name": "Adjustable Dumbbell Pair 24kg (Demo)", "category": "strength",
     "description": "Dial-adjustable dumbbells, 2.5-24 kg per hand. Demo catalogue entry.",
     "price_inr": 14999, "stock": 22, "specs": {"range_kg": "2.5-24", "increment_kg": 2.5}},
    {"id": "demo-bench-pro", "name": "Pro Adjustable Bench (Demo)", "category": "strength",
     "description": "Flat/incline/decline bench rated for home strength training. Demo catalogue entry.",
     "price_inr": 9999, "stock": 9, "specs": {"positions": 7, "max_load_kg": 250}},
    {"id": "demo-power-rack", "name": "Home Power Rack (Demo)", "category": "strength",
     "description": "Squat rack with pull-up bar and safety arms for garage gyms. Demo catalogue entry.",
     "price_inr": 35999, "stock": 3, "specs": {"max_load_kg": 350, "footprint_cm": "120x140"}},
    {"id": "demo-kettlebell-set", "name": "Cast Iron Kettlebell Set (Demo)", "category": "strength",
     "description": "8 kg, 12 kg and 16 kg cast iron kettlebells. Demo catalogue entry.",
     "price_inr": 6499, "stock": 18, "specs": {"weights_kg": [8, 12, 16]}},
    {"id": "demo-elliptical-e5", "name": "E5 Elliptical Cross Trainer (Demo)", "category": "elliptical",
     "description": "Low-impact elliptical with heart-rate grips. Demo catalogue entry.",
     "price_inr": 42999, "stock": 0, "specs": {"stride_mm": 460, "max_user_kg": 120}},
    {"id": "demo-yoga-mat", "name": "6mm Anti-Skid Yoga Mat (Demo)", "category": "accessories",
     "description": "Extra-thick exercise mat with carry strap. Demo catalogue entry.",
     "price_inr": 1299, "stock": 60, "specs": {"thickness_mm": 6}},
    {"id": "demo-resistance-bands", "name": "Resistance Bands Set of 5 (Demo)", "category": "accessories",
     "description": "Loop bands from light to extra-heavy with storage bag. Demo catalogue entry.",
     "price_inr": 899, "stock": 85, "specs": {"levels": 5}},
    {"id": "demo-home-gym-kit", "name": "Home Gym Starter Kit (Demo)", "category": "bundle",
     "description": "Adjustable dumbbells, bench, bands and mat bundle for beginners. Demo catalogue entry.",
     "price_inr": 24999, "stock": 7, "specs": {"includes": ["dumbbells", "bench", "bands", "mat"]}},
]

DOCS = [
    ("Delivery and Installation Policy (Demo)",
     """Delivery and installation policy for the Afton Fitness demo store.
Standard delivery takes 3 to 7 business days within the demo service area. Large equipment such as treadmills, power racks and ellipticals includes free doorstep delivery on demo orders above Rs 20,000. Installation is free for treadmills and power racks within city limits and is scheduled within 48 hours of delivery. Customers should keep a clear space ready before the installation visit and ensure lift or staircase access for large boxes. If delivery is missed twice, the demo store may charge a re-delivery fee. Delivery timelines can change during festivals and severe weather, and the support team confirms the slot on WhatsApp before dispatch."""),
    ("Warranty and Returns Policy (Demo)",
     """Warranty and returns policy for the Afton Fitness demo store.
Demo treadmills carry a 2 year motor warranty and 1 year warranty on parts and labour. Exercise bikes and rowers carry a 1 year warranty. Accessories carry a 6 month manufacturing-defect warranty. Warranty does not cover damage from misuse, water exposure, voltage fluctuation without a stabiliser, or commercial gym use of home equipment. Unused products can be returned within 7 days in original packaging. Used equipment is inspected before any refund decision. To start a warranty claim, raise a support ticket with your order details and a short video of the issue."""),
    ("Treadmill Buying Guide (Demo)",
     """How to choose a treadmill for home use in India.
For walking and light jogging, a 1.75 to 2.0 HP motor and a belt around 400 by 1100 mm is usually enough. Regular runners should look for at least 2.5 HP, a wider belt near 450 mm, and auto incline. Check the maximum user weight and keep at least 20 kg of headroom above the heaviest user. Measure your room and door width before ordering, and prefer a foldable deck for small flats. A cushioned deck reduces joint impact. Use a voltage stabiliser where power fluctuation is common, lubricate the belt as instructed, and keep the area behind the treadmill clear for safety."""),
    ("Home Gym Starter Guide (Demo)",
     """Building a home gym on a budget.
Start with adjustable dumbbells, an adjustable bench, resistance bands and a mat. That combination covers push, pull, legs and core training for most beginners. Add a spin bike or rower later for cardio if space allows. A power rack makes sense only when you train with a barbell regularly and have ceiling height and floor protection. Rubber flooring tiles protect tiles and reduce noise. Prioritise equipment you will use three times a week over impressive machines that gather dust. The demo home gym starter kit bundles dumbbells, bench, bands and a mat for beginners."""),
    ("Payments, EMI and Offers (Demo)",
     """Payments, EMI and offers for the Afton Fitness demo store.
The demo store accepts UPI, cards and net banking. EMI options depend on the customer's bank and card eligibility and are confirmed at checkout or by the sales team. Demo prices shown by the assistant come only from the demo catalogue. The assistant cannot promise discounts, price matches or special offers. For a formal quotation, bulk orders, or commercial gym setup pricing, ask the assistant to create a sales lead and the team will respond with a written quote."""),
    ("Support and Service FAQ (Demo)",
     """Support and service frequently asked questions.
For a product that stops working, first check the power cable, safety key on treadmills, and the fuse. If the issue continues, raise a support ticket describing the model, the error shown, and when the problem started. Spare parts such as belts, motors and consoles are ordered after diagnosis. Annual maintenance visits include belt alignment, lubrication, bolt tightening and motor cleaning. Customers can ask the assistant for a ticket status using their ticket id. For urgent safety issues such as smoke, sparking or a burning smell, switch off the equipment and contact support immediately."""),
    ("Commercial Gym Setup (Demo)",
     """Commercial gym setup enquiries.
Afton Fitness demo also handles enquiries for apartment gyms, office fitness rooms and small commercial gyms. A typical starter commercial setup includes cardio machines, a strength zone with racks and benches, dumbbells, flooring and mirrors. Pricing for commercial projects is quote-based because layout, flooring and installation vary by site. The assistant cannot invent a commercial package price. Share your city, floor area and budget range and ask for a sales lead so the team can prepare a site-specific quotation."""),
]


def product_dict(p) -> dict:
    return {
        "id": p.id, "name": p.name, "category": p.category, "description": p.description,
        "price_inr": p.price_inr, "stock": p.stock,
        "in_stock": p.stock > 0,
        "specs": json.loads(p.specs or "{}"),
        "demo_data": True,
    }
