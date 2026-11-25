"""Starting course rates: the CapyCourse rates from the Excel file (Setup AK:AN), used only until the owner imports
the Excel file or changes them under Course rates. (No made-up people: the owner uses the real data, 25 Nov 2026.)"""

COURSE_RATES = [("English", "Private", 45000, 5000), ("English", "Group", 45000, 5000), ("English", "Kids", 55000, 5000),
                ("Mandarin", "Private", 55000, 5000), ("Mandarin", "Group", 100000, 10000),
                ("Mandarin", "Kids", 65000, 5000), ("Mentoring", "Private", 50000, 5000)]


def add_course_rates(db):
    for subject, class_type, price, admin in COURSE_RATES:
        db.run("INSERT INTO course_rates (subject, class_type, price, admin_fee) VALUES (?, ?, ?, ?) "
               "ON CONFLICT (subject, class_type) DO NOTHING", subject, class_type, price, admin)
    db.commit()
