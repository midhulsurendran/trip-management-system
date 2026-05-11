from flask import Flask, render_template, request, redirect, session, url_for
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "trip_mgmt_system_2026_final_key"
DATABASE = 'trip_database.db'

# --- Database Helper ---
def db_query(query, args=(), one=False, commit=False):
    with sqlite3.connect(DATABASE) as conn:
        conn.row_factory = sqlite3.Row 
        cur = conn.execute(query, args)
        if commit:
            conn.commit()
            return cur.lastrowid
        rv = cur.fetchall()
        return (rv[0] if rv else None) if one else rv

# --- Landing & Authentication ---

@app.route('/')
def landing():
    """The attractive landing page with the 'Explore' button."""
    return render_template('landing.html')

@app.route('/login-page')
def login_page():
    """Renders the login/index page after clicking Explore."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # Collect data from the registration form
        data = (
            request.form['name'], 
            request.form['email'], 
            request.form['phone'],
            request.form['username'], 
            request.form['password'], 
            request.form['state'],
            request.form['district'], 
            request.form['security_question'],
            request.form['security_answer'], 
            'user' # Default role
        )
        try:
            # Insert into database
            db_query("""INSERT INTO users (name, email, phone, username, password, state, 
                        district, security_question, security_answer, role) 
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", data, commit=True)
            
            # Return attractive Success Popup using SweetAlert2
            return '''
                <script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
                <script>
                    window.onload = function() {
                        Swal.fire({
                            title: 'Registration Successful!',
                            text: 'Your account has been created. You can now log in.',
                            icon: 'success',
                            confirmButtonText: 'Go to Login',
                            confirmButtonColor: '#0066ff',
                            allowOutsideClick: false
                        }).then((result) => {
                            if (result.isConfirmed) {
                                window.location.href = "/login-page";
                            }
                        });
                    };
                </script>
            '''
        except sqlite3.IntegrityError:
            # Handle duplicate username or email errors
            return '''
                <script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
                <script>
                    window.onload = function() {
                        Swal.fire({
                            title: 'Registration Failed',
                            text: 'Username or Email already exists. Please try another.',
                            icon: 'error',
                            confirmButtonText: 'Try Again',
                            confirmButtonColor: '#ef4444'
                        }).then((result) => {
                            if (result.isConfirmed) {
                                window.history.back();
                            }
                        });
                    };
                </script>
            '''
    return render_template('register.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    role = request.form['role']
    
    user = db_query("SELECT * FROM users WHERE username=? AND password=? AND role=?", 
                    (username, password, role), one=True)
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['role'] = user['role']
        return redirect(url_for('dashboard'))
    return "Invalid credentials! <a href='/login-page'>Try again</a>"

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        user = db_query("""SELECT * FROM users WHERE username=? AND security_question=? 
                           AND security_answer=?""", 
                        (request.form['username'], request.form['security_question'], 
                         request.form['security_answer']), one=True)
        if user:
            db_query("UPDATE users SET password=? WHERE id=?", 
                     (request.form['new_password'], user['id']), commit=True)
            return "Password updated! <a href='/login-page'>Login Now</a>"
        return "Verification failed! <a href='/forgot-password'>Try again</a>"
    return render_template('forgot_password.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('landing'))

# --- User Dashboard & Profile ---

@app.route('/dashboard')
def dashboard():
    # 1. Security Check: Ensure user is logged in
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    user_id = session['user_id']

    # 2. Fetch Regular Trip Bookings
    # We pull all columns for the specific user to display in the main table
    trips = db_query("SELECT * FROM bookings WHERE user_id=? ORDER BY id DESC", (user_id,))

    # 3. Fetch Dream Project (EMI) Plans
    # This pulls the luxury projects the user has planned using the EMI calculator
    dream_projects = db_query("SELECT * FROM dream_projects WHERE user_id=? ORDER BY id DESC", (user_id,))

    # 4. Render the Dashboard with both datasets
    return render_template(
        'dashboard.html', 
        trips=trips, 
        dream_projects=dream_projects
    )

@app.route('/admin-panel')
def admin_panel():
    if session.get('role') != 'admin':
        return redirect(url_for('login_page'))
    
    # Fetching all bookings so the admin can see feedback across the system
    trips = db_query("SELECT * FROM bookings")
    
    # Calculate Total Earnings for the analytics card
    approved_trips = db_query("SELECT total_cost FROM bookings WHERE status='Approved'")
    total_earnings = sum(trip['total_cost'] or 0 for trip in approved_trips)
    
    return render_template('admin_dashboard.html', trips=trips, total_earnings=total_earnings)

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session: return redirect(url_for('login_page'))
    if request.method == 'POST':
        db_query("UPDATE users SET name=?, phone=?, state=?, district=? WHERE id=?", 
                 (request.form['name'], request.form['phone'], request.form['state'], 
                  request.form['district'], session['user_id']), commit=True)
        return redirect(url_for('profile'))
    user = db_query("SELECT * FROM users WHERE id=?", (session['user_id'],), one=True)
    return render_template('profile.html', user=user)

# --- Booking Module ---

@app.route('/book', methods=['GET', 'POST'])
def book_trip():
    if 'user_id' not in session: return redirect(url_for('login_page'))
    
    if request.method == 'POST':
        # Mapping the 3-page wizard data to the database tuple
        data = (
            session['user_id'], 
            request.form['category'], 
            request.form['trip_type'],
            request.form['state'], 
            request.form['locations'],
            request.form['travel_dates'],
            request.form['duration_type'],
            request.form.get('num_days', 1),
            request.form.get('stay_needed', 'No'),
            request.form['vehicle_pref'],
            request.form['total_seats'],
            request.form['food_needed'],
            request.form.get('veg_count', 0),
            request.form.get('nonveg_count', 0)
        )
        
        # INSERT matches the new schema (duration_type instead of duration)
        db_query("""INSERT INTO bookings (
                        user_id, category, trip_type, state, locations, dates, 
                        duration_type, num_days, stay_needed, vehicle_pref, 
                        total_seats, food_needed, veg_count, nonveg_count
                    ) 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", data, commit=True)
        
        return redirect(url_for('dashboard'))
    return render_template('book_trip.html')

@app.route('/print-ticket/<int:booking_id>')
def print_ticket(booking_id):
    if 'user_id' not in session: 
        return redirect(url_for('login_page'))
    
    # We select b.transport specifically to ensure the name is never null
    query = """
        SELECT b.*, b.transport AS assigned_vehicle_name,
               f.vehicle_type, f.vehicle_place, 
               f.seats, f.driver_name, f.driver_phone
        FROM bookings b
        LEFT JOIN fleet f ON LOWER(b.transport) = LOWER(f.vehicle_name)
        WHERE b.id=? AND b.user_id=?
    """
    trip = db_query(query, (booking_id, session['user_id']), one=True)
    
    if trip and trip['status'] == 'Approved':
        itinerary = db_query("SELECT * FROM daily_itinerary WHERE booking_id=? ORDER BY day_number", 
                             (booking_id,))
        return render_template('ticket.html', trip=trip, itinerary=itinerary)
    
    return "Ticket not available."

@app.route('/guide-costs')
def guide_costs():
    # If you aren't logged in, it's still okay to view rates
    return render_template('guide_costs.html')

# --- Admin Module: Fleet & Assignments ---

@app.route('/admin/fleet', methods=['GET', 'POST'])
def manage_fleet():
    if session.get('role') != 'admin':
        return redirect(url_for('login_page'))
        
    if request.method == 'POST':
        data = (
            request.form['v_type'],
            request.form['v_name'],
            request.form['v_place'],
            request.form['seats'],
            request.form['d_name'],
            request.form['d_phone'],
            request.form['km_cost']
        )
        db_query("""INSERT INTO fleet (vehicle_type, vehicle_name, vehicle_place, 
                    seats, driver_name, driver_phone, cost_per_km) 
                    VALUES (?, ?, ?, ?, ?, ?, ?)""", data, commit=True)
        return redirect(url_for('manage_fleet'))
        
    vehicles = db_query("SELECT * FROM fleet")
    return render_template('manage_fleet.html', vehicles=vehicles)

@app.route('/rate-trip/<int:booking_id>')
def rate_trip(booking_id):
    if 'user_id' not in session: return redirect(url_for('login_page'))
    return render_template('feedback.html', booking_id=booking_id)

# Route for the "Explorer" (Packages) button
@app.route('/packages')
def packages_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    # Fetch all packages from the database to display to the user
    all_packages = db_query("SELECT * FROM packages")
    return render_template('packages.html', packages=all_packages)

# Route for the "Dream Project" button
@app.route('/dream-planner')
def dream_planner():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
        
    return render_template('dream_planner.html')

@app.route('/admin/dream-projects')
def view_dream_projects():
    if session.get('role') != 'admin': return redirect('/')
    
    # Fetch user dream project requests
    projects = db_query("""
        SELECT d.*, u.name as user_name, u.phone 
        FROM dream_projects d 
        JOIN users u ON d.user_id = u.id
    """)
    return render_template('admin_dream_view.html', projects=projects)

@app.route('/save-dream-project', methods=['POST'])
def save_dream_project():
    if 'user_id' not in session: return redirect('/login')
    
    user_id = session['user_id']
    dest = request.form['destination']
    budget = request.form['total_estimate']
    months = request.form['emi_months']
    emi = request.form['monthly_installment']
    
    db_query("INSERT INTO dream_projects (user_id, destination, total_estimate, emi_months, monthly_installment) VALUES (?, ?, ?, ?, ?)", 
             (user_id, dest, budget, months, emi), commit=True)
    
    return '''
        <script>
            alert("Your Dream Project has been submitted! Admin will review and contact you soon.");
            window.location.href = "/dashboard";
        </script>
    '''

@app.route('/admin/approve-emi/<int:project_id>', methods=['POST'])
def approve_emi(project_id):
    if session.get('role') != 'admin': 
        return redirect('/')
    
    # Update status to Approved
    db_query("UPDATE dream_projects SET status='Approved' WHERE id=?", (project_id,), commit=True)
    
    return '''
        <script>
            alert("EMI Project Approved Successfully!");
            window.location.href = "/admin/dream-projects";
        </script>
    '''

@app.route('/admin/reject-emi/<int:project_id>', methods=['POST'])
def reject_emi(project_id):
    if session.get('role') != 'admin': 
        return redirect('/')
    
    # Update status to Rejected
    db_query("UPDATE dream_projects SET status='Rejected' WHERE id=?", (project_id,), commit=True)
    
    return '''
        <script>
            alert("EMI Project Rejected.");
            window.location.href = "/admin/dream-projects";
        </script>
    '''

@app.route('/submit-feedback/<int:booking_id>', methods=['POST'])
def submit_feedback(booking_id):
    rating = request.form['rating']
    comments = request.form['comments']
    
    db_query("UPDATE bookings SET rating=?, feedback=? WHERE id=?", 
             (rating, comments, booking_id), commit=True)
             
    return "<h3>Thank you for your feedback!</h3><a href='/dashboard'>Return to Dashboard</a>"


@app.route('/admin/assign/<int:booking_id>', methods=['GET', 'POST'])
def assign_trip(booking_id):
    if request.method == 'POST':
        # 1. Update main booking status
        db_query("UPDATE bookings SET status='Approved', total_cost=? WHERE id=?", 
                 (request.form['total_cost'], booking_id), commit=True)
        
        # 2. Get number of days from database
        booking = db_query("SELECT num_days FROM bookings WHERE id=?", (booking_id,), one=True)
        
        # 3. Save each day's details to the itinerary table
        for i in range(1, booking['num_days'] + 1):
            day_data = (
                booking_id, i, 
                request.form[f'hotel_day_{i}'],
                request.form[f'bf_item_{i}'], request.form[f'bf_res_{i}'],
                request.form[f'lu_item_{i}'], request.form[f'lu_res_{i}'],
                request.form[f'di_item_{i}'], request.form[f'di_res_{i}']
            )
            db_query("""INSERT INTO daily_itinerary 
                        (booking_id, day_number, hotel_name, breakfast_item, breakfast_res, 
                         lunch_item, lunch_res, dinner_item, dinner_res) 
                        VALUES (?,?,?,?,?,?,?,?,?)""", day_data, commit=True)
        
        return redirect(url_for('admin_panel'))
    
    # GET logic (fetch booking and fleet)
    booking = db_query("SELECT * FROM bookings WHERE id=?", (booking_id,), one=True)
    fleet = db_query("SELECT * FROM fleet")
    return render_template('admin_assign.html', booking=booking, fleet=fleet)

# --- Cancellation & Feedback ---

@app.route('/cancel/<int:booking_id>', methods=['POST'])
def cancel_trip(booking_id):
    db_query("UPDATE bookings SET status='Cancelled', cancel_reason=? WHERE id=?", 
             (request.form['reason'], booking_id), commit=True)
    return redirect(url_for('dashboard'))

@app.route('/admin/manage-packages', methods=['GET', 'POST'])
def manage_packages():
    if session.get('role') != 'admin': return redirect('/')
    
    if request.method == 'POST':
        # Capture new package details
        p_type = request.form['pack_type']
        name = request.form['name']
        desc = request.form['description']
        price = request.form['price_per_pax']
        
        db_query("INSERT INTO packages (pack_type, name, description, price_per_pax) VALUES (?, ?, ?, ?)", 
                 (p_type, name, desc, price), commit=True)
        return redirect(url_for('manage_packages'))
    
    all_packages = db_query("SELECT * FROM packages")
    return render_template('admin_packages.html', packages=all_packages)

if __name__ == '__main__':
    if not os.path.exists(DATABASE):
        import database
        database.init_db()
    app.run(debug=True)