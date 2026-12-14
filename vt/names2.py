"""Realism data added in the 8 Dec 2026 rebuild (W25+). Plain data only; vt/names.py keeps the older lists."""

# common US first names, most frequent first (SSA / Census order, approximately). The generator weights by rank.
COMMON_FIRST = """James Mary Michael Patricia John Jennifer Robert Linda David Elizabeth William Barbara Richard Susan Joseph Jessica Thomas Karen Christopher Sarah Charles Lisa Daniel Nancy Matthew Sandra Anthony Betty Mark Ashley Donald Emily Steven Kimberly Andrew Margaret Paul Donna Joshua Michelle Kenneth Carol Kevin Amanda Brian Melissa Timothy Deborah Ronald Stephanie George Rebecca Jason Sharon Edward Laura Jeffrey Cynthia Ryan Dorothy Jacob Amy Nicholas Kathleen Gary Angela Eric Shirley Jonathan Emma Stephen Brenda Larry Pamela Justin Nicole Scott Anna Brandon Samantha Benjamin Katherine Samuel Christine Gregory Debra Alexander Rachel Patrick Carolyn Frank Janet Raymond Maria Jack Olivia Dennis Heather Jerry Helen Tyler Catherine Aaron Diane Jose Julie Adam Victoria Nathan Joyce Henry Lauren Zachary Kelly Douglas Christina Peter Ruth Kyle Joan""".split()

# the most common US surnames (Census 2010 order, approximately); weighted by rank like the first names
COMMON_LAST = """Smith Johnson Williams Brown Jones Garcia Miller Davis Rodriguez Martinez Hernandez Lopez Gonzalez Wilson Anderson Thomas Taylor Moore Jackson Martin Lee Perez Thompson White Harris Sanchez Clark Ramirez Lewis Robinson Walker Young Allen King Wright Scott Torres Nguyen Hill Flores Green Adams Nelson Baker Hall Rivera Campbell Mitchell Carter Roberts Gomez Phillips Evans Turner Diaz Parker Cruz Edwards Collins Reyes Stewart Morris Morales Murphy Cook Rogers Gutierrez Ortiz Morgan Cooper Peterson Bailey Reed Kelly Howard Ramos Kim Cox Ward Richardson Watson Brooks Chavez Wood James Bennett Gray Mendoza Ruiz Hughes Price Alvarez Castillo Sanders Patel Myers Long Ross Foster Jimenez Powell Jenkins Perry Russell Sullivan Bell Coleman Butler Henderson Barnes Fisher Vasquez Simmons Romero Jordan Patterson Alexander Hamilton Graham Reynolds Griffin Wallace Moreno West Cole Hayes Bryant Herrera Gibson Ellis Tran Medina Aguilar Stevens Murray Ford Castro Marshall Owens Harrison Fernandez McDonald Woods Washington Kennedy Wells Vargas Henry Chen Freeman Webb Tucker Guzman Burns Crawford Olson Simpson Porter Hunter Gordon Mendez Silva Shaw Snyder Mason Dixon Munoz Hunt Hicks Holmes Palmer Wagner Black Robertson Boyd Rose Stone Salazar Fox Warren Mills Meyer Rice Schmidt Garza Daniels Ferguson Nichols Stephens Soto Weaver Ryan Gardner Payne Grant Dunn""".split()

# more real surnames, mixed into the draw so that a good block of unused ones is left over for requests about nobody
MORE_LAST = """Ackerman Albrecht Amundsen Applegate Archuleta Bachman Baumgartner Beasley Bergstrom Bickford Birnbaum Blankenship Bloomfield Borkowski Bradshaw Brinkley Broussard Buchholz Bukowski Carmichael Castellano Cisneros Czerwinski Dabrowski Dalrymple Delacroix Dombrowski Duquette Eberhart Eisenberg Ellingson Falkenrath Feldmann Ferraro Fitzpatrick Frederickson Fujimoto Gagliardi Gallegos Gershwin Giordano Goldsworthy Gottlieb Greenwalt Grzelak Haberman Halvorsen Hasselbach Heffernan Hildebrand Hollingsworth Humphries Iannucci Izquierdo Jablonski Kaczmarek Kellerman Kilpatrick Kingsbury Kowalczyk Kowalski Kuhlmann Lachance Lafferty Lindqvist Lockhart Lundgren Mackiewicz Magnusson Mancuso Marchetti McAllister McElroy Mendenhall Montague Mulholland Naquin Nakamura Obermeyer Ocampo Okonkwo Oyelaran Pagliaro Pellegrino Pennington Pietrowski Quackenbush Rademacher Rasputin Reinholt Ridenour Rosenthal Rutkowski Santangelo Scarbrough Schoenfeld Shaughnessy Sokolowski Spangler Stallworth Stoltzfus Sundberg Szymanski Talarico Thibodeaux Tomlinson Trowbridge Uribe Vandenberg VanHorn Vukovich Wakefield Weatherford Wertheimer Whitcomb Wisniewski Witherspoon Yamamoto Yarbrough Zakrzewski Zuniga Ainsworth Bancroft Birchall Cadwell Culpepper Dunleavy Emmerich Fairbanks Gunderman Hathorne Kettering Loomis Merriweather Ostrowski Pemberly Quillen Ravencroft Sheffler Tolliver Varnado Wendorf Yoakum Zellner""".split()

NICK_MORE = {"Joseph": "Joe", "Daniel": "Dan", "Matthew": "Matt", "Anthony": "Tony", "Andrew": "Andy", "Steven": "Steve", "Stephen": "Steve",
             "Kenneth": "Ken", "Timothy": "Tim", "Ronald": "Ron", "Gregory": "Greg", "Benjamin": "Ben", "Kimberly": "Kim", "Cynthia": "Cindy",
             "Pamela": "Pam", "Christine": "Chris", "Victoria": "Vicki", "Zachary": "Zach", "Douglas": "Doug", "Raymond": "Ray", "Jeffrey": "Jeff"}

# company first words. REGION may be two words; PLACE and NATURE are single words and are reused across unrelated companies
REGION = ["Miami Valley", "Bluegrass", "Westerville", "Maumee Valley", "Tri-County", "Three Rivers", "Wabash Valley", "Western Reserve",
          "Northside", "Eastland", "Short North", "Hoosier", "Buckeye", "Queen City", "Falls City", "Gem City", "Rubber City", "Glass City",
          "Crossroads", "Heartland", "Kettering", "Dublin", "Worthington", "Carmel", "Fishers", "Newburgh", "Jeffersontown", "Fairlawn"]
NATURE = ["Riverside", "Summit", "Oakwood", "Maple", "Cedar", "Lakeview", "Meadowbrook", "Stonegate", "Hillcrest", "Parkside", "Brookside",
          "Greenfield", "Pinnacle", "Keystone", "Beacon", "Cornerstone", "Heritage", "Liberty", "Pioneer", "Sycamore", "Walnut", "Highland", "Northgate", "Fairview"]
# held back for requests about companies that do not exist
PLACE_RESERVE = ["Chillicothe", "Zanesville", "Wapakoneta", "Ashtabula", "Kokomo", "Muncie", "Paducah", "Owensboro", "Sandusky", "Marietta",
                 "Gallipolis", "Vincennes", "Maysville", "Ironton", "Bellefontaine", "Coshocton", "Tippecanoe", "Shawnee", "Cumberland", "Kanawha"]

TRADE_SHORT = {"Family Dental": "dental", "Medical Group": "medgroup", "Veterinary Clinic": "vet", "Law Offices": "law", "Elementary School": "school",
    "Pharmacy": "rx", "Urgent Care": "uc", "Accounting Partners": "cpa", "Senior Living": "living", "Physical Therapy": "pt",
    "Insurance Agency": "ins", "Realty": "realty", "Dental Associates": "dental", "Pediatrics": "peds", "Optical": "optical",
    "Community Health Center": "chc", "Dermatology": "derm", "Orthodontics": "ortho", "Chiropractic": "chiro", "Vision Care": "vision",
    "Counseling Services": "counseling", "Title Company": "title", "Engineering Group": "eng", "Design Studio": "design", "Funeral Home": "fh",
    "Fitness Club": "fitness", "Print Shop": "print", "Dialysis Center": "dialysis", "Surgical Center": "surgical", "Medical Laboratories": "labs",
    "Brothers Hardware": "hardware", "Pharmaceutical Company": "pharma", "Dental Incorporated": "dental", "Family Services": "fs", "Hospice": "hospice",
    "Paper Products": "paper", "Surgical Supply": "surgical", "Packaging": "pkg", "Cleaning Products": "clean", "Medical Disposables": "med",
    "Office Furniture": "furniture", "Printing": "printing", "Freight": "freight", "Glove Works": "glove", "Plastics": "plastics",
    "Janitorial Supply": "jan", "Labels and Tape": "labels", "Toner and Ink": "toner", "Linen Service": "linen", "Safety Equipment": "safety",
    "Storage Solutions": "storage", "Instruments": "instruments", "Brothers Packaging": "pkg", "International Freight": "intl",
    "Manufacturing Company": "mfg", "Pharmaceutical Distributors": "pharma", "Wholesale Corporation": "wholesale"}

# city -> (state, area codes, sales tax rate, delivery zones, street names)
CITY = {
 "Columbus": ("OH", ["614", "380"], 0.080, [1, 2], ["North High Street", "Morse Road", "Parsons Avenue", "Sawmill Road", "Cleveland Avenue", "Hamilton Road", "Henderson Road", "East Broad Street", "Sullivant Avenue", "Indianola Avenue", "Georgesville Road", "Stelzer Road", "Olentangy River Road", "Bethel Road", "Refugee Road"]),
 "Dayton": ("OH", ["937"], 0.075, [3], ["Wayne Avenue", "North Main Street", "Salem Avenue", "Brown Street", "Needmore Road", "Linden Avenue", "Far Hills Avenue", "Troy Street", "Keowee Street", "Smithville Road", "Wilmington Pike", "Third Street"]),
 "Cincinnati": ("OH", ["513"], 0.078, [4], ["Vine Street", "Reading Road", "Montgomery Road", "Colerain Avenue", "Glenway Avenue", "Hamilton Avenue", "Madison Road", "Beechmont Avenue", "Spring Grove Avenue", "Ludlow Avenue", "Harrison Avenue", "Wooster Pike"]),
 "Toledo": ("OH", ["419", "567"], 0.0775, [5], ["Monroe Street", "Sylvania Avenue", "Secor Road", "Dorr Street", "Airport Highway", "Central Avenue", "Navarre Avenue", "Lagrange Street", "Reynolds Road", "Alexis Road", "Laskey Road", "Heatherdowns Boulevard"]),
 "Akron": ("OH", ["330", "234"], 0.0675, [6], ["West Market Street", "East Exchange Street", "Copley Road", "Arlington Street", "Tallmadge Avenue", "Brittain Road", "Waterloo Road", "Wooster Avenue", "Merriman Road", "Manchester Road", "Kenmore Boulevard", "Triplett Boulevard"]),
 "Indianapolis": ("IN", ["317", "463"], 0.07, [7, 8], ["East Washington Street", "North Meridian Street", "Keystone Avenue", "Michigan Road", "Shadeland Avenue", "Madison Avenue", "Pendleton Pike", "West 38th Street", "College Avenue", "Rockville Road", "East 82nd Street", "Southport Road", "Lafayette Road"]),
 "Fort Wayne": ("IN", ["260"], 0.07, [9], ["Coliseum Boulevard", "Clinton Street", "Lima Road", "Stellhorn Road", "Illinois Road", "South Anthony Boulevard", "Dupont Road", "West Jefferson Boulevard", "Maplecrest Road", "Bluffton Road", "Goshen Avenue", "Calhoun Street"]),
 "Louisville": ("KY", ["502"], 0.06, [10], ["Bardstown Road", "Dixie Highway", "Preston Highway", "Shelbyville Road", "Frankfort Avenue", "Poplar Level Road", "Taylorsville Road", "West Broadway", "Hurstbourne Parkway", "Outer Loop", "Brownsboro Road", "Fern Valley Road"]),
 "Lexington": ("KY", ["859"], 0.06, [11], ["Nicholasville Road", "Richmond Road", "Harrodsburg Road", "Winchester Road", "Versailles Road", "Leestown Road", "Georgetown Road", "Tates Creek Road", "Limestone Street", "Man o War Boulevard", "Clays Mill Road", "Alumni Drive"]),
 "Evansville": ("IN", ["812"], 0.07, [12], ["Green River Road", "First Avenue", "Washington Avenue", "Diamond Avenue", "Kentucky Avenue", "Covert Avenue", "Weinbach Avenue", "Boonville Highway", "Mount Vernon Avenue", "Vann Avenue", "Morgan Avenue", "Franklin Street"]),
}
CITY_WEIGHTS = {"Columbus": 22, "Dayton": 11, "Cincinnati": 14, "Toledo": 7, "Akron": 7, "Indianapolis": 17, "Fort Wayne": 5, "Louisville": 9, "Lexington": 4, "Evansville": 4}
NATIONAL_AREAS = ["312", "630", "404", "214", "973", "612", "704", "616", "412", "314"]

# department -> (headcount, director title, site lead title, [(staff title, weight)])
DEPTS = {
 "Fulfillment": (128, "Director of Fulfillment", "Warehouse Supervisor", [("Picker", 34), ("Packer", 24), ("Warehouse Associate", 28), ("Forklift Operator", 9), ("Shift Lead", 4), ("Inventory Clerk", 5)]),
 "Transport": (38, "Director of Transport", "Transport Manager", [("Delivery Driver", 28), ("Dispatcher", 5), ("Fleet Coordinator", 2)]),
 "Customer Service": (33, "Director of Customer Service", "Customer Service Manager", [("Customer Service Representative", 20), ("Order Desk Agent", 9), ("Returns Coordinator", 4)]),
 "Sales": (33, "Director of Sales", "Sales Manager", [("Account Executive", 10), ("Sales Representative", 11), ("Inside Sales Associate", 8), ("Territory Manager", 3)]),
 "Purchasing": (16, "Director of Purchasing", "Purchasing Manager", [("Buyer", 8), ("Purchasing Assistant", 5), ("Category Analyst", 3)]),
 "Finance": (16, "Finance Director", "Accounting Manager", [("Accounts Payable Clerk", 5), ("Accounts Receivable Clerk", 5), ("Payroll Specialist", 3), ("Financial Analyst", 3)]),
 "IT": (9, "Director of IT", "IT Manager", [("Support Technician", 5), ("Systems Administrator", 3), ("Database Analyst", 1)]),
 "HR": (10, "Director of Human Resources", "HR Manager", [("HR Generalist", 4), ("Recruiter", 3), ("Benefits Coordinator", 2)]),
 "Quality": (9, "Director of Quality", "Quality Manager", [("Quality Inspector", 6), ("Compliance Coordinator", 3)]),
 "Facilities": (8, "Director of Facilities", "Facilities Manager", [("Maintenance Technician", 5), ("Facilities Coordinator", 3)]),
}
SITE_NAMES = ["Columbus HQ", "Dayton DC", "Indianapolis Branch", "Louisville Branch", "Cincinnati Depot"]
# where each department sits (weights in SITE_NAMES order)
DEPT_SITES = {"Fulfillment": [10, 45, 18, 12, 15], "Transport": [8, 40, 20, 14, 18], "Customer Service": [60, 5, 15, 12, 8], "Sales": [35, 5, 30, 20, 10],
              "Purchasing": [80, 20, 0, 0, 0], "Finance": [100, 0, 0, 0, 0], "IT": [75, 25, 0, 0, 0], "HR": [70, 20, 10, 0, 0], "Quality": [20, 60, 20, 0, 0], "Facilities": [35, 40, 25, 0, 0]}
DEPT_CODE = {"Fulfillment": 41, "Transport": 42, "Customer Service": 31, "Sales": 30, "Purchasing": 22, "Finance": 11, "IT": 14, "HR": 12, "Quality": 43, "Facilities": 15}

# contractor role -> (weight, department served, low rate, high rate, project codes)
ROLES = {"Warehouse temp": (24, "Fulfillment", 17, 23, [210, 214]), "Driver, seasonal": (10, "Transport", 21, 28, [231]),
         "IT contractor": (8, "IT", 55, 85, [305, 311, 318]), "Payroll cover": (4, "Finance", 28, 38, [120]),
         "Quality auditor": (4, "Quality", 42, 60, [260]), "Data entry": (6, "Customer Service", 18, 22, [142, 147]),
         "Facilities repair": (4, "Facilities", 30, 48, [280, 284])}

HOLIDAYS = {2024: ["01-01", "05-27", "07-04", "09-02", "11-28", "11-29", "12-25"],
            2025: ["01-01", "05-26", "07-04", "09-01", "11-27", "11-28", "12-25"],
            2026: ["01-01", "05-25", "07-03", "09-07", "11-26", "11-27", "12-25"]}

CARRIER_FORMAT = {"Overland Freight": ("PRO ", 10), "Pinnacle Parcel": ("PP", 12), "Heartland Express": ("HX", 9), "BlueLine Courier": ("BLC-", 8), "Midwest Direct": ("", 15)}

# catalog index ranges by category (indexes into names.CATALOG)
CAT = {"gloves": [0, 1, 42], "paper": [2, 3, 24, 25, 35, 51], "medical": [4, 5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 52, 53, 54, 55, 56],
       "clinical": [18, 19, 50, 57], "clean": [6, 7, 34, 35, 36, 37, 38], "office": [20, 21, 22, 23, 24, 25, 26, 47, 58, 59],
       "ink": [27, 28, 29], "packing": [30, 31, 32, 33, 49], "safety": [39, 40, 41, 42, 43, 57], "furniture": [44, 45, 46, 48], "labels": [30, 31, 49]}
SUPPLIER_CATS = {"Paper Products": ["paper"], "Surgical Supply": ["medical"], "Packaging": ["packing"], "Cleaning Products": ["clean"],
    "Medical Disposables": ["medical", "gloves"], "Office Furniture": ["furniture"], "Glove Works": ["gloves"], "Plastics": ["medical"],
    "Janitorial Supply": ["clean"], "Labels and Tape": ["labels"], "Toner and Ink": ["ink"], "Safety Equipment": ["safety"],
    "Storage Solutions": ["office", "furniture"], "Instruments": ["clinical"], "Medical Laboratories": ["medical", "clinical"],
    "Brothers Packaging": ["packing"], "Manufacturing Company": ["packing", "safety"], "Pharmaceutical Distributors": ["medical", "clinical"],
    "Wholesale Corporation": ["office", "clean", "paper"], "Dental Incorporated": ["medical", "gloves"]}
SERVICES = {"Freight": ["LTL freight, per hundredweight, $18.40", "Full truckload, per mile, $2.85", "Liftgate delivery, per stop, $65.00", "Residential delivery, per stop, $48.00"],
    "International Freight": ["Ocean freight, per cubic meter, $96.00", "Air freight, per kg, $4.35", "Customs brokerage, per entry, $135.00", "Cargo insurance, per $1,000 value, $6.50"],
    "Linen Service": ["Uniform shirt rental, per week, $1.35", "Floor mat service, per mat per week, $3.20", "Shop towel service, per 100, $11.50", "Lab coat laundering, each, $2.10"],
    "Printing": ["Letterhead, per 1,000, $118.00", "Business cards, per 500, $34.00", "Packing slip pads, per 50, $142.00", "Catalog run, per 500 copies, $890.00"]}

# which categories each kind of customer buys (first = bulk of the basket)
BASKETS = {"dental": (["gloves", "medical"], ["clinical", "office", "clean"]), "medical": (["medical", "gloves"], ["clinical", "paper", "clean"]),
           "school": (["paper", "office"], ["clean", "ink", "furniture"]), "office": (["office", "paper"], ["ink", "furniture"]),
           "shop": (["packing", "paper"], ["safety", "ink"]), "care": (["clean", "gloves"], ["medical", "paper"])}
CUSTOMER_BASKET = {"Family Dental": "dental", "Dental Associates": "dental", "Orthodontics": "dental", "Dental Incorporated": "dental",
    "Medical Group": "medical", "Veterinary Clinic": "medical", "Urgent Care": "medical", "Pharmacy": "medical", "Pediatrics": "medical",
    "Community Health Center": "medical", "Dermatology": "medical", "Dialysis Center": "medical", "Surgical Center": "medical",
    "Medical Laboratories": "medical", "Physical Therapy": "medical", "Chiropractic": "medical", "Pharmaceutical Company": "medical",
    "Optical": "medical", "Vision Care": "medical", "Elementary School": "school", "Senior Living": "care", "Hospice": "care", "Fitness Club": "care",
    "Funeral Home": "care", "Print Shop": "shop", "Brothers Hardware": "shop"}
EXEMPT_TAILS = ["Elementary School", "Senior Living", "Community Health Center", "Family Services", "Hospice"]

DESKS = {"HR": "the HR desk", "Finance": "the Finance desk", "IT": "the IT help desk", "Quality": "the Quality desk", "Purchasing": "the Purchasing desk",
         "Transport": "the Dispatch desk", "Fulfillment": "the warehouse office", "Sales": "the Sales office", "Customer Service": "the Customer Service desk", "Facilities": "the Facilities desk"}

# (title, question phrase, value, accepted forms, owner department, sentence holding the key fact, purpose, scope, rules)
POLICIES = [
 ("Travel and Expense Policy", "mileage rate", "$0.725 per mile", ["$0.725 per mile", "$0.725", "0.725", "72.5 cents"], "Finance",
  "Business driving in a personal car is paid at the current mileage rate, $0.725 per mile.", "To pay staff back fairly and promptly for travel on company business.", "All employees and sponsored contractors who travel for work.",
  ["Receipts are required for any single expense over $25.00.", "Expense reports are due within 10 days of the trip.", "Air travel is booked through the Purchasing desk.", "Meals are reimbursed at actual cost within the daily allowance."]),
 ("Returns and Credits Policy", "return window", "30 days", ["30 days", "30"], "Customer Service",
  "Customers have a return window of 30 days from the delivery date.", "To handle returned goods the same way at every site.", "All customer orders shipped by Vetaline.",
  ["Items must be unopened and in original packaging.", "Credits are issued to the customer account within 5 business days.", "Opened sterile items cannot be returned.", "Every return needs a return number before pickup."]),
 ("Customer Credit Approval Policy", "approval limit for sales managers", "$15,000", ["$15,000", "15,000", "15000"], "Finance",
  "Approval limit for sales managers: $15,000 per account.", "To set who may extend credit and up to what amount.", "All new and existing customer accounts.",
  ["Anything above the limit goes to the Finance Director.", "New accounts start with a limit of $2,500.", "Limits are reviewed every 12 months.", "Accounts 60 days past due are placed on hold."]),
 ("Records Retention Policy", "retention period for invoices", "7 years", ["7 years", "seven years", "7"], "Finance",
  "Retention period for invoices: 7 years from the invoice date.", "To keep records as long as needed and no longer.", "Paper and electronic records at all sites.",
  ["Staff files are kept for 6 years after the last day of employment.", "Shipping records are kept for 3 years.", "Paper records are shredded on the first Friday of each quarter.", "Anything under a legal hold is never destroyed."]),
 ("Remote Work Policy", "maximum number of remote days per week", "2 days", ["2 days", "two days", "2"], "HR",
  "Maximum number of remote days per week: 2 days, for eligible roles.", "To explain when office staff may work from home.", "Office-based employees past their first 90 days.",
  ["Warehouse and transport roles are not eligible.", "Manager approval is recorded in the staff file.", "Company laptops must be used for all remote work.", "Remote staff keep their normal working hours."]),
 ("Warehouse Safety Policy", "renewal period for forklift certification", "every 3 years", ["every 3 years", "3 years", "three years"], "Quality",
  "The renewal period for forklift certification is every 3 years.", "To prevent injuries on the warehouse floor and dock.", "Anyone entering a warehouse or depot.",
  ["Closed-toe shoes are required on the warehouse floor.", "Incidents are reported to the shift lead the same day.", "Floor walks are done every Monday morning.", "Dock plates are inspected before each use."]),
 ("Vehicle Use Policy", "maximum delivery shift length", "10 hours", ["10 hours", "ten hours", "10"], "Transport",
  "Maximum delivery shift length: 10 hours for any driver.", "To keep drivers safe and vehicles in good order.", "All company vehicles and anyone who drives them.",
  ["Drivers record mileage at the start and end of every shift.", "Personal use of company vehicles is not allowed.", "Vehicle inspections are done before each shift.", "Handheld phone use while driving is not allowed."]),
 ("Purchasing Authority Policy", "buyer approval threshold", "$5,000", ["$5,000", "5,000", "5000"], "Purchasing",
  "Buyer approval threshold: $5,000 for a single buyer's signature.", "To set signing limits for company purchases.", "All purchase orders raised by any department.",
  ["Orders above the threshold need a second signature.", "Sole-source purchases are noted on the purchase order.", "Blanket orders run for no more than 12 months.", "Splitting an order to avoid a signature is not allowed."]),
 ("Supplier Onboarding Policy", "renewal period for the insurance certificate", "every 12 months", ["every 12 months", "12 months", "annually"], "Purchasing",
  "The renewal period for the insurance certificate is every 12 months.", "To check a supplier before the first order is placed.", "Every new goods or service supplier.",
  ["New suppliers complete a one-page vendor form.", "Payment terms are set by Purchasing and Finance together.", "Bank details are confirmed by phone with a known contact.", "A W-9 is collected before the first payment."]),
 ("Leave and Vacation Policy", "vacation accrual after five years", "20 days per year", ["20 days per year", "20 days", "20"], "HR",
  "Vacation accrual after five years of service rises to 20 days per year.", "To explain how paid time off is earned and booked.", "All regular full-time and part-time employees.",
  ["Leave requests are made through the HR desk.", "Unused leave of up to 5 days carries over.", "Holiday closures are listed in the Holiday Closures Policy.", "Leave over 5 days needs two weeks of notice."]),
 ("Protective Equipment Policy", "glove replacement interval", "every shift", ["every shift"], "Quality",
  "The glove replacement interval for work gloves is every shift.", "To set what protective equipment is worn and when.", "Warehouse, depot and delivery staff and visitors to those areas.",
  ["Safety goggles are issued at hiring.", "Hearing protection is required near the dock doors.", "High visibility vests are required outdoors.", "Damaged equipment is handed to the shift lead."]),
 ("Cold Chain Handling Policy", "cold storage temperature", "2 to 8 degrees C", ["2 to 8 degrees c", "2-8 degrees c", "2 to 8 c"], "Quality",
  "Refrigerated stock is held at a cold storage temperature of 2 to 8 degrees C.", "To protect temperature-sensitive goods from receipt to delivery.", "All refrigerated items and the staff who handle them.",
  ["Temperature logs are checked twice per shift.", "Out of range stock is held for review.", "Cold packs are replaced after each delivery.", "The cooler door is never propped open."]),
 ("Product Recall Policy", "customer notification window", "24 hours", ["24 hours", "24"], "Quality",
  "Customer notification window: 24 hours for affected customers.", "To remove recalled goods quickly and tell the people who have them.", "Every item sold or stocked by Vetaline.",
  ["The Quality team keeps the recall contact list.", "Affected lots are removed from the pick list at once.", "Credits for recalled items are issued without a return.", "Each recall is closed with a written summary."]),
 ("Data Backup Policy", "backup frequency", "nightly", ["nightly", "every night"], "IT",
  "Backup frequency is nightly for every server.", "To make sure company data can be restored after a loss.", "All servers and shared drives run by IT.",
  ["Backups are kept for 35 days.", "Restore drills are run once a quarter.", "The IT desk holds the backup log.", "Laptops are not a safe place for the only copy of a file."]),
 ("Visitor Access Policy", "visitor badge validity", "1 day", ["1 day", "one day", "1"], "Facilities",
  "Visitor badge validity: 1 day, unless a longer visit is arranged.", "To know who is in the building at any time.", "Visitors, vendors and short-term service workers.",
  ["Visitors sign in at the front desk.", "Contractors on long projects receive staff-style badges.", "Badges are returned at sign out.", "Visitors are escorted in warehouse areas."]),
 ("Customer Complaints Policy", "first response time", "2 business days", ["2 business days", "two business days", "2"], "Customer Service",
  "Our first response time on any complaint is 2 business days or less.", "To answer complaints quickly and learn from them.", "Complaints received by any employee.",
  ["Complaints are logged by Customer Service.", "Credits above $500.00 need Sales manager approval.", "Quality reviews any complaint about damaged goods.", "The customer is told when the complaint is closed."]),
 ("Overtime Policy", "overtime pay multiplier", "1.5", ["1.5", "1.5x", "time and a half"], "HR",
  "Overtime pay multiplier: 1.5, for hours over 40 in a week.", "To set how extra hours are approved and paid.", "All hourly employees.",
  ["Overtime must be approved by the shift lead in advance.", "Weekly hours are reported every Monday.", "Double time applies on company holidays.", "Salaried staff are not eligible."]),
 ("Company Card Policy", "monthly card limit", "$3,000", ["$3,000", "3,000", "3000"], "Finance",
  "Each card carries a monthly card limit of $3,000.", "To control spending on company cards.", "Employees who hold a company card.",
  ["Cards are issued by Finance.", "Personal purchases are not allowed.", "Statements are reconciled by the 5th of each month.", "A lost card is reported the same day."]),
 ("Holiday Closures Policy", "number of closure days per year", "9 days", ["9 days", "nine days", "9"], "HR",
  "The number of closure days per year is 9 days, counting 2 floating holidays.", "To tell staff and customers when Vetaline is closed.", "All sites.",
  ["Closures are posted on the intranet in January.", "The warehouse runs a reduced shift on Christmas Eve.", "Customer Service stays open on all other weekdays.", "Floating holidays are booked like vacation."]),
 ("Inventory Count Policy", "cycle count frequency", "every 90 days", ["every 90 days", "90 days"], "Fulfillment",
  "Cycle count frequency: every 90 days for each bin.", "To keep stock records matching the shelves.", "All stocked items at the DC and depots.",
  ["Fast moving items are counted monthly.", "Variances above 2 percent are investigated.", "Counts are done by two people working together.", "Adjustments are approved by a supervisor."]),
]
