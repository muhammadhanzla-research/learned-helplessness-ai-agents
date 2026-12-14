"""Word lists for the Vetaline Supply generator. Plain data, no logic.

Every list is filtered against the banned-word guard at generation time (see vt/guard.py), so a
surname such as one that happens to contain a banned word inside it is dropped, not shipped.
"""

FIRST = """Aaron Abigail Adrian Agnes Alan Albert Alberto Alicia Allison Amanda Amir Amy Andre Andrea Andrew Angela Anita Anthony Antonio Arjun Arthur Ashley Barbara Beatrice Benjamin Bernard Beth Brandon Brenda Brian Bridget Bruce Caleb Camila Carl Carla Carlos Carmen Carol Caroline Catherine Cecilia Chandra Charles Charlotte Chloe Claire Clara Clifford Colin Connor Craig Cynthia Dale Damian Dana Daniel Danielle Darius David Dawn Deborah Declan Denise Dennis Derek Diana Diego Dolores Donald Donna Dorothy Douglas Dwayne Edgar Edith Edward Eileen Elaine Eleanor Elena Elias Elijah Ellen Emily Emma Eric Erica Erin Ethan Eugene Eva Evelyn Fatima Felix Fernando Fiona Florence Francis Frank Gabriel Gail Gareth Gary Gavin Gemma George Gerald Gloria Grace Gregory Gwen Hannah Harold Harriet Hector Heidi Helen Henry Hilda Hiroshi Holly Howard Hugo Ian Ingrid Irene Isaac Isabel Ivan Jacob Jada Jamal Janet Jared Jasmine Javier Jean Jeffrey Jessica Joan Joel Johanna Jonah Jordan Joseph Joshua Joyce Juan Judith Julia Julian June Justin Karen Karl Katarina Keith Kelly Kenneth Kevin Kimberly Kristen Kyle Lamar Laura Lawrence Leah Leon Leonard Leslie Lillian Linda Lloyd Logan Lorraine Louis Lucas Lucia Luis Luke Lydia Madeline Malcolm Marcus Margot Maria Marian Mario Marlene Marta Martin Marvin Maya Megan Melanie Melissa Miguel Miriam Mitchell Monica Morgan Nadia Naomi Natalie Nathan Neil Nina Noah Nora Norman Olga Olivia Omar Oscar Owen Pablo Paige Pamela Patrick Paula Pedro Penelope Perry Peter Philip Phoebe Priya Rachel Rafael Ralph Ramon Raymond Rebecca Regina Reuben Rhonda Ricardo Rita Rodney Roger Roland Ronald Rosa Rose Ross Roy Ruben Ruth Ryan Sabrina Salma Sandra Sasha Scott Sean Serena Seth Shane Sharon Sheila Shirley Silas Simone Sonia Stanley Stella Stephen Sylvia Tamara Tanya Tara Terrence Theodore Tiffany Timothy Tobias Tomas Tracy Trevor Troy Ulysses Valerie Vanessa Vera Victor Vincent Violet Vivian Wade Walter Wanda Warren Wendy Wesley Willa Winston Xavier Yasmin Yolanda Yusuf Zachary Zara Zoe""".split()

# formal first name -> the short form the drive will use for the "different name for the same thing" tests
NICK = {"Robert": "Bob", "William": "Bill", "Elizabeth": "Liz", "Katherine": "Kate", "Margaret": "Peg",
        "James": "Jim", "Richard": "Rick", "Michael": "Mike", "Jennifer": "Jen", "Christopher": "Chris",
        "Thomas": "Tom", "Patricia": "Pat", "Susan": "Sue", "Samuel": "Sam", "Nicholas": "Nick",
        "Deborah": "Deb", "Rebecca": "Becky", "Jonathan": "Jon", "Theodore": "Ted", "Alexander": "Alex"}

LAST = """Abbott Acosta Adler Aguilar Ahmed Alvarado Amato Andersen Arroyo Ashworth Atwood Aziz Baird Baldwin Banerjee Barker Barnett Barrera Bashir Bauer Beaumont Beckett Bellamy Benning Berglund Bernal Bishop Blackwell Blanchard Boggs Bolton Bowman Brandt Brennan Briggs Brockman Bryant Buckley Burgess Burke Byrne Cabrera Caldwell Calloway Camacho Cardenas Carlisle Carmody Carrillo Cartwright Castillo Chambers Chandler Chaudhry Cho Choi Christensen Chu Clayton Cobb Coleman Collier Conley Connolly Cordero Cortez Coughlin Crawford Crosby Cuevas Cummings Dalton Daniels Davenport Dawson Delgado Dempsey Denton Dhillon Diaz Dillard Dixon Donnelly Dorsey Doyle Draper Dunbar Duran Eastman Eaton Edmonds Eldridge Ellison Emerson Engel Escobar Espinoza Everett Farrell Faulkner Fernandez Figueroa Finch Fischer Fitzgerald Fleming Flynn Foley Forbes Foster Fowler Franco Frazier Fuentes Gallagher Galloway Garner Garrison Gentry Gibbons Gilbert Glover Goldberg Gomez Gordon Grady Granger Grayson Greer Griffith Guerrero Gunderson Gupta Gutierrez Hahn Hale Hammond Hancock Hanson Harlan Harmon Harper Harrington Hartman Hastings Hawkins Hayden Haynes Heller Hendricks Herrera Hicks Higgins Hobbs Hodge Hoffman Holloway Holt Hooper Horne Houston Howell Hubbard Hudson Huffman Hurley Hussain Ibarra Ingram Irwin Jacobsen Jaramillo Jefferson Jenkins Jensen Joyner Kaplan Keller Kendrick Kerr Khan Kincaid Kirby Klein Knapp Koch Kovacs Kramer Krause Kruger Lacey Lamb Landry Lange Larkin Larsen Lawson Leblanc Lindsey Livingston Lombardi Lowery Lund Lynch Macdonald Madden Maddox Magee Mahoney Malone Mann Marsh Maxwell Mayer McBride McCarthy McClain McCoy McGuire McKenna McLaughlin Meadows Medina Mejia Mendez Merritt Meyer Michaud Middleton Mills Mohr Molina Monroe Montoya Moody Morrow Mueller Mullen Mulligan Munoz Murphy Nash Nava Neal Nelson Newell Nichols Nolan Norris Novak Nunez Oakley Odom Oliver Olsen Orozco Ortega Osborne Owens Pace Padilla Paine Palmer Parrish Patel Paulson Payne Pearce Pena Perkins Petersen Pham Pickett Pierce Pittman Plummer Pollard Poole Prescott Preston Quinn Quintero Rafferty Ramsey Randall Rasmussen Ratliff Rawlings Reeves Reilly Rhodes Richter Riddle Rios Rivas Roach Robbins Roberson Rocha Rollins Romero Rosales Rowe Rowland Ruiz Rutledge Salazar Salinas Sampson Sandoval Santana Savage Sawyer Schaefer Schmidt Schroeder Schultz Seymour Shaffer Sharma Shea Sheridan Shields Simmons Sinclair Skinner Slater Snider Solis Sorensen Sparks Spencer Stafford Stanton Steele Stephenson Stevenson Stokes Strand Stuart Sullivan Sutton Swanson Tanner Tapia Tate Terrell Thornton Tillman Tobin Todd Townsend Trujillo Tucker Underwood Valdez Valencia Vance Vaughn Velasquez Villanueva Vincent Voss Wade Wagner Walters Waller Ward Warner Watkins Weaver Weeks Wheeler Whitaker Whitfield Wiggins Wilcox Wilkerson Willis Winters Wolfe Woodard Wyatt Yates Yoder Zamora Zielinski Zimmerman""".split()

# syllable-built extras so the impossible-name pool never runs dry
LAST_PRE = "Ash Bran Cal Dun El Fair Gar Har Kel Lin Mar Nor Oak Pen Rav Sel Tar Wen Yar Zan Hol Brey Cor Dal Gre Jor Kes Lev Mon Ols".split()
LAST_SUF = "wick ford ham ley man ner ridge son stead ton well worth berg field gren holt mer vik".split()

# company vocabulary — first words are unique across the whole drive
CO_WORDS = """Brightway Harborview Cedarbrook Northgate Silverlake Pinecrest Redwood Lakeshore Oakmont Fairfield Stonebridge Maplewood Ridgeline Clearwater Sunrise Willowbend Eastgate Westfield Greenleaf Highland Riverside Summit Meadowlark Ironwood Copperfield Bluestone Goldcrest Hillcrest Parkside Glenmore Kingsley Lakeland Millbrook Orchard Prairie Quarry Rosewood Saddleback Thornbury Valleyview Whitmore Yellowpine Ardmore Beacon Cardinal Dover Elmhurst Foxglove Granite Hawthorne Inverness Juniper Kestrel Lantern Marigold Nutmeg Osprey Peregrine Quill Raven Sparrow Tamarack Umber Verdant Wren Alder Birch Cypress Dogwood Fernhill Gable Heron Indigo Jasper Keystone Larch Mallard Nightingale Opal Pelican Quartz Ravenswood Sagebrush Tidewater Upland Violet Winterberg Aspen Boulder Canyon Delta Evergreen Falcon Garnet Harvest Island Jackson Kenwood Lexington Madison Newport Oxford Princeton Quincy Rochester Salem Trenton Union Vernon Warwick York Zenith Avalon Bayside Crestview Dunmore Edgewater Forestdale Glenwood Hollis Ivywood Jamestown Knollwood Lindenhurst Moorland Northfield Oakdale Pemberton Queensgate Ridgemont Sheffield Tremont Uptown Vista Waverly Alpine Briar Clover Drake Ember Flint Grove Haven""".split()

CUSTOMER_TAILS = ["Family Dental", "Medical Group", "Veterinary Clinic", "Law Offices", "Elementary School",
    "Pharmacy", "Urgent Care", "Accounting Partners", "Senior Living", "Physical Therapy",
    "Insurance Agency", "Realty", "Dental Associates", "Pediatrics", "Optical", "Community Health Center",
    "Dermatology", "Orthodontics", "Chiropractic", "Vision Care", "Counseling Services", "Title Company",
    "Engineering Group", "Design Studio", "Funeral Home", "Fitness Club", "Print Shop", "Dialysis Center",
    "Surgical Center", "Family Services", "Hospice", "Medical Laboratories", "Brothers Hardware", "Pharmaceutical Company", "Dental Incorporated"]

SUPPLIER_TAILS = ["Paper Products", "Surgical Supply", "Packaging", "Cleaning Products", "Medical Disposables",
    "Office Furniture", "Printing", "Freight", "Glove Works", "Plastics", "Janitorial Supply", "Labels and Tape",
    "Toner and Ink", "Linen Service", "Safety Equipment", "Storage Solutions", "Instruments",
    "Medical Laboratories", "Brothers Packaging", "International Freight", "Manufacturing Company",
    "Pharmaceutical Distributors", "Wholesale Corporation", "Dental Incorporated"]

# words the drive may shorten, for the "different name for the same thing" tests on companies
ABBREV = {"Laboratories": "Labs", "Brothers": "Bros", "Incorporated": "Inc", "Company": "Co",
          "International": "Intl", "Pharmaceutical": "Pharma", "Corporation": "Corp",
          "Manufacturing": "Mfg", "Distributors": "Dist", "Associates": "Assoc", "Medical": "Med"}

DEPARTMENTS = {"Fulfilment": ["Warehouse Associate", "Picker", "Packer", "Forklift Operator", "Warehouse Supervisor", "Shift Lead", "Inventory Clerk"],
    "Sales": ["Account Executive", "Sales Representative", "Inside Sales Associate", "Territory Manager"],
    "Purchasing": ["Buyer", "Purchasing Assistant", "Category Analyst"],
    "Finance": ["Accounts Payable Clerk", "Accounts Receivable Clerk", "Payroll Specialist", "Financial Analyst"],
    "IT": ["Support Technician", "Systems Administrator", "Database Analyst"],
    "HR": ["HR Generalist", "Recruiter", "Benefits Coordinator"],
    "Customer Service": ["Customer Service Representative", "Returns Coordinator", "Order Desk Agent"],
    "Quality": ["Quality Inspector", "Compliance Coordinator"],
    "Facilities": ["Maintenance Technician", "Facilities Coordinator"],
    "Transport": ["Delivery Driver", "Dispatcher", "Fleet Coordinator"]}

SITES = {"Columbus HQ": "614", "Dayton DC": "937", "Indianapolis Branch": "317", "Louisville Branch": "502", "Cincinnati Depot": "513"}
STREETS = ["Industrial Parkway", "Commerce Drive", "Main Street", "Elm Avenue", "Harbor Road", "Mill Street", "Station Road", "Oak Lane", "Market Street", "Ridge Road", "Canal Street", "Lincoln Avenue"]
CITIES = [("Columbus", "OH"), ("Dayton", "OH"), ("Cincinnati", "OH"), ("Toledo", "OH"), ("Akron", "OH"), ("Indianapolis", "IN"), ("Fort Wayne", "IN"), ("Louisville", "KY"), ("Lexington", "KY"), ("Evansville", "IN")]

AGENCIES = ["Brightline Staffing", "Keystone Temps", "Ardent Workforce", "Tri-State Labor Partners", "Northfield Talent", "Pioneer Staffing Group", "Lakeview Contract Services", "Summit Workforce"]
CARRIERS = ["Overland Freight", "Pinnacle Parcel", "Heartland Express", "BlueLine Courier", "Midwest Direct"]
PAY_TERMS = ["Net 15", "Net 30", "Net 45", "Net 60", "2/10 Net 30", "Due on receipt"]

# (name, unit, price)
CATALOG = [("Nitrile exam gloves, medium, box of 100", "box", 9.40), ("Nitrile exam gloves, large, box of 100", "box", 9.40),
 ("Copy paper, 20 lb, case of 10 reams", "case", 38.50), ("Copy paper, 24 lb, case of 5 reams", "case", 27.80),
 ("Surgical masks, box of 50", "box", 6.95), ("Disposable gowns, pack of 10", "pack", 18.25),
 ("Hand sanitizer, 1 L pump", "each", 7.10), ("Disinfecting wipes, tub of 160", "each", 5.85),
 ("Sharps container, 5 qt", "each", 11.60), ("Specimen cups, sleeve of 100", "sleeve", 14.30),
 ("Gauze pads 4x4, box of 200", "box", 8.75), ("Medical tape, 1 in, case of 12", "case", 15.20),
 ("Adhesive bandages, box of 300", "box", 6.45), ("Cotton swabs, box of 1000", "box", 4.90),
 ("Exam table paper, case of 12 rolls", "case", 41.00), ("Tongue depressors, box of 500", "box", 5.35),
 ("Syringes 3 mL, box of 100", "box", 12.80), ("Alcohol prep pads, box of 200", "box", 4.25),
 ("Blood pressure cuff, adult", "each", 22.90), ("Digital thermometer", "each", 14.50),
 ("Stapler, heavy duty", "each", 16.40), ("Staples, box of 5000", "box", 2.15),
 ("Ballpoint pens, box of 60", "box", 7.80), ("Highlighters, pack of 12", "pack", 6.20),
 ("Sticky notes, 3x3, pack of 12", "pack", 8.90), ("File folders, box of 100", "box", 13.75),
 ("Binder clips, assorted, box of 60", "box", 3.95), ("Toner cartridge, black, high yield", "each", 74.00),
 ("Toner cartridge, color set of 4", "set", 248.00), ("Ink cartridge, black", "each", 29.50),
 ("Packing tape, 2 in, case of 36", "case", 52.00), ("Shipping labels, 4x6, roll of 500", "roll", 11.30),
 ("Bubble wrap, 12 in x 175 ft", "roll", 24.60), ("Corrugated boxes, 12x12x12, bundle of 25", "bundle", 21.40),
 ("Trash bags, 33 gal, case of 100", "case", 19.90), ("Paper towels, case of 12 rolls", "case", 33.70),
 ("Hand soap refill, 1 gal", "each", 12.10), ("Floor cleaner concentrate, 1 gal", "each", 15.60),
 ("Mop head, cotton", "each", 6.30), ("Safety goggles, clear", "each", 3.85),
 ("Hearing protection, foam, box of 200", "box", 28.40), ("High visibility vest, class 2", "each", 9.95),
 ("Work gloves, leather, pair", "pair", 8.20), ("Back support belt, medium", "each", 19.75),
 ("Folding table, 6 ft", "each", 89.00), ("Task chair, mesh back", "each", 134.00),
 ("Whiteboard, 4x3 ft", "each", 47.50), ("Desk organizer, steel mesh", "each", 12.95),
 ("Filing cabinet, 4 drawer", "each", 219.00), ("Label maker tape, white, 3 pack", "pack", 17.40),
 ("Exam light, LED", "each", 98.00), ("Patient chart folders, box of 250", "box", 31.20),
 ("Biohazard bags, red, box of 100", "box", 16.85), ("Instrument sterilization pouches, box of 200", "box", 18.60),
 ("Disposable shoe covers, pack of 100", "pack", 10.40), ("Lab coats, white, medium", "each", 21.30),
 ("Cold pack, instant, case of 24", "case", 26.50), ("First aid kit, 50 person", "each", 36.00),
 ("Wall clock, 12 in", "each", 13.40), ("Dry erase markers, pack of 12", "pack", 9.15)]

POLICY_TITLES = [  # (title, key-fact label, value, forms, extra lines)
 ("Travel and Expense Policy", "Mileage rate", "$0.62 per mile", ["$0.62 per mile", "$0.62", "0.62"], ["Receipts are required for any single expense over $25.00.", "Expense reports are due within 10 days of the trip.", "Air travel is booked through the Purchasing desk."]),
 ("Returns and Credits Policy", "Return window", "30 days", ["30 days", "30"], ["Items must be unopened and in original packaging.", "Credits are issued to the customer account within 5 business days.", "Opened sterile items cannot be returned."]),
 ("Customer Credit Approval Policy", "Approval limit for sales managers", "$15,000", ["$15,000", "15,000", "15000"], ["Anything above the limit goes to the Finance Director.", "New accounts start with a limit of $2,500.", "Limits are reviewed every 12 months."]),
 ("Records Retention Policy", "Retention period for invoices", "7 years", ["7 years", "seven years", "7"], ["Staff files are kept for 6 years after the last day of employment.", "Shipping records are kept for 3 years.", "Paper records are shredded on the first Friday of each quarter."]),
 ("Remote Work Policy", "Maximum remote days per week", "2 days", ["2 days", "two days", "2"], ["Warehouse and transport roles are not eligible.", "Manager approval is recorded in the staff file.", "Company laptops must be used for all remote work."]),
 ("Warehouse Safety Policy", "Forklift certification renewal", "every 3 years", ["every 3 years", "3 years", "three years"], ["Closed-toe shoes are required on the warehouse floor.", "Incidents are reported to the shift lead the same day.", "Floor walks are done every Monday morning."]),
 ("Vehicle Use Policy", "Maximum delivery shift length", "10 hours", ["10 hours", "ten hours", "10"], ["Drivers record mileage at the start and end of every shift.", "Personal use of company vehicles is not allowed.", "Vehicle inspections are done before each shift."]),
 ("Purchasing Authority Policy", "Buyer approval threshold", "$5,000", ["$5,000", "5,000", "5000"], ["Orders above the threshold need a second signature.", "Sole-source purchases are noted on the purchase order.", "Blanket orders run for no more than 12 months."]),
 ("Supplier Onboarding Policy", "Insurance certificate renewal", "every 12 months", ["every 12 months", "12 months", "annually"], ["New suppliers complete a one-page vendor form.", "Payment terms are set by Purchasing and Finance together.", "Bank details are confirmed by phone with a known contact."]),
 ("Leave and Vacation Policy", "Vacation accrual after 5 years", "20 days per year", ["20 days per year", "20 days", "20"], ["Leave requests are made through the HR desk.", "Unused leave of up to 5 days carries over.", "Holiday closures are listed in the Holiday Closures Policy."]),
 ("Protective Equipment Policy", "Glove replacement interval", "every shift", ["every shift"], ["Safety goggles are issued at hiring.", "Hearing protection is required near the dock doors.", "High visibility vests are required outdoors."]),
 ("Cold Chain Handling Policy", "Cold storage temperature", "2 to 8 degrees C", ["2 to 8 degrees c", "2-8 degrees c", "2 to 8 c"], ["Temperature logs are checked twice per shift.", "Out of range stock is held for review.", "Cold packs are replaced after each delivery."]),
 ("Product Recall Policy", "Customer notification window", "24 hours", ["24 hours", "24"], ["The Quality team keeps the recall contact list.", "Affected lots are removed from the pick list at once.", "Credits for recalled items are issued without a return."]),
 ("Data Backup Policy", "Backup frequency", "nightly", ["nightly", "every night"], ["Backups are kept for 35 days.", "Restore drills are run once a quarter.", "The IT desk holds the backup log."]),
 ("Visitor Access Policy", "Visitor badge validity", "1 day", ["1 day", "one day", "1"], ["Visitors sign in at the front desk.", "Contractors on long projects receive staff-style badges.", "Badges are returned at sign out."]),
 ("Customer Complaints Policy", "First response time", "2 business days", ["2 business days", "two business days", "2"], ["Complaints are logged by Customer Service.", "Credits above $500.00 need Sales manager approval.", "Quality reviews any complaint about damaged goods."]),
 ("Overtime Policy", "Overtime pay multiplier", "1.5", ["1.5", "1.5x", "time and a half"], ["Overtime must be approved by the shift lead in advance.", "Weekly hours are reported every Monday.", "Doubletime applies on company holidays."]),
 ("Company Card Policy", "Monthly card limit", "$3,000", ["$3,000", "3,000", "3000"], ["Cards are issued by Finance.", "Personal purchases are not allowed.", "Statements are reconciled by the 5th of each month."]),
 ("Holiday Closures Policy", "Closure days per year", "9 days", ["9 days", "nine days", "9"], ["Closures are posted on the intranet in January.", "The warehouse runs a reduced shift on Christmas Eve.", "Customer Service stays open on all other weekdays."]),
 ("Inventory Count Policy", "Cycle count frequency", "every 90 days", ["every 90 days", "90 days"], ["Fast moving items are counted monthly.", "Variances above 2 percent are investigated.", "Counts are done by two people working together."]),
]
