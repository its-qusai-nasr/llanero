# 📚 Llanero Library Management App

## Overview
A simple, efficient library management system for tracking customer time, managing subscriptions, handling orders, and generating business reports.

## 🗃️ Database Schema Overview

### Core Tables

#### 1. **customers** - Customer Management
- Stores customer information (name, mobile, email)
- Tracks subscription status and types (weekly/monthly)
- Maintains running totals for spent amount and hours

#### 2. **sessions** - Time Tracking
- Records check-in/check-out times
- Calculates hourly charges (free for subscription holders)
- Links to customer and optional orders

#### 3. **products** - Inventory Management
- Manages snacks, beverages, and other items
- Tracks stock levels with low-stock alerts
- Handles expiration dates with early warnings
- Configurable pricing

#### 4. **orders** & **order_items** - Sales System
- Records customer purchases
- Links to current session if applicable
- Supports multiple payment methods
- Detailed line items for each order

#### 5. **expenses** - Business Expense Tracking
- Records all business costs
- Categorized for better reporting
- Auto-assigns current date if not specified

#### 6. **config** - Settings Management
- Configurable hourly rates
- Subscription pricing (weekly/monthly)
- Other system settings

### Key Features in Schema

✅ **Automatic Calculations**: Triggers handle stock updates and totals  
✅ **Audit Trail**: Activity log tracks all changes  
✅ **Smart Views**: Pre-built queries for common reports  
✅ **Flexible Pricing**: Configurable rates and prices  
✅ **Inventory Alerts**: Low stock and expiration warnings  
✅ **Subscription Logic**: Free time for active subscribers  

## 📋 Development Todo List

### 🏗️ **Foundation Phase**
- [ ] Setup Flask project structure with virtual environment
- [ ] Create database schema and initial migration
- [ ] Implement configuration management system for rates and prices

### 👥 **Customer Management Phase**
- [ ] Create customer registration and management system
- [ ] Implement weekly and monthly subscription management
- [ ] Build subscription logic to charge only for orders when active

### ⏰ **Time Tracking Phase**
- [ ] Build check-in functionality to record customer entry
- [ ] Implement time tracking and hourly rate calculations
- [ ] Create check-out system with total price calculation

### 🛒 **Sales & Inventory Phase**
- [ ] Build product catalog for snacks and beverages
- [ ] Implement order creation and management for purchases
- [ ] Create inventory tracking with stock levels and alerts
- [ ] Implement low stock and expiration date alerts

### 💰 **Financial Management Phase**
- [ ] Build expense recording system with categories
- [ ] Create monthly and weekly revenue reporting
- [ ] Implement profit calculation and reporting

### 📊 **Analytics & Reports Phase**
- [ ] Build analytics for hot hours and usage patterns
- [ ] Create reports for customers with most visiting time
- [ ] Create reports for most ordered items
- [ ] Create data backup and export functionality

### 🎨 **User Interface Phase**
- [ ] Design simple, cute, and easy-to-use interface
- [ ] Ensure mobile-friendly responsive design
- [ ] Implement comprehensive error handling and validation

### 🚀 **Deployment Phase**
- [ ] Write and run tests for core functionality
- [ ] Configure deployment to Railway or Render
- [ ] Setup production environment configuration
- [ ] Create user documentation and setup instructions

## 🔄 Business Logic Flow

### Check-in Process:
1. Search/select customer
2. Check subscription status
3. Record check-in time
4. Start session tracking

### During Session:
- Add orders (snacks/beverages)
- Items automatically deducted from inventory
- Running total calculated

### Check-out Process:
1. Calculate time spent
2. Apply charges:
   - **With Subscription**: Only order charges
   - **Without Subscription**: Time charges + order charges
3. Process payment
4. Close session

### Reports Generated:
- **Revenue**: Daily/weekly/monthly totals
- **Profit**: Revenue minus expenses and cost of goods
- **Analytics**: Peak hours, popular items, frequent customers
- **Inventory**: Stock levels, expiration alerts

## 📱 Target Features

### Core Functionality:
- ✅ Simple customer check-in/out
- ✅ Configurable hourly rates
- ✅ Subscription management
- ✅ Order processing
- ✅ Expense tracking
- ✅ Comprehensive reporting

### Smart Features:
- 🔔 Low stock alerts
- 📅 Expiration date warnings
- 📊 Business analytics
- 💾 Data export capabilities
- 📱 Mobile-friendly interface

## 🎯 Success Metrics

- **Ease of Use**: One-click check-in/out
- **Accuracy**: Automatic calculations with no errors  
- **Insights**: Clear business analytics
- **Efficiency**: Faster than manual tracking
- **Reliability**: Data backup and recovery

## 🐳 Docker Deployment

### Quick Start with Docker

#### Option 1: Using the Helper Script (Recommended)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/llanero.git
   cd llanero
   ```

2. **Run the setup:**
   ```bash
   ./docker-helper.sh setup  # Creates .env and builds images
   ./docker-helper.sh start  # Starts the application
   ```

3. **For development:**
   ```bash
   ./docker-helper.sh start-dev  # Starts with hot reload
   ```

4. **For production:**
   ```bash
   ./docker-helper.sh start-prod  # Starts with nginx and backups
   ```

#### Option 2: Manual Docker Compose

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/llanero.git
   cd llanero
   ```

2. **Copy and configure environment file:**
   ```bash
   cp env.docker.example .env
   # Edit .env with your custom settings
   ```

3. **Build and run with Docker Compose:**
   ```bash
   # Basic setup (just the app)
   docker-compose up -d

   # With nginx proxy (for production)
   docker-compose --profile production up -d

   # With automated backups
   docker-compose --profile with-backup up -d

   # With both nginx and backups
   docker-compose --profile production --profile with-backup up -d
   ```

4. **Access the application:**
   - Open your browser to `http://localhost:5000` (or port configured in .env)
   - The database will be automatically initialized on first run
   - Default categories and configuration will be created

### Docker Configuration Options

#### Environment Variables

Key environment variables in `.env`:

```bash
# Flask Settings
FLASK_ENV=production
SECRET_KEY=your-secret-key-here  # IMPORTANT: Change this!

# Business Configuration
LIBRARY_NAME=Llanero Library
DEFAULT_HOURLY_RATE=3500
DEFAULT_WEEKLY_SUBSCRIPTION=100000
DEFAULT_MONTHLY_SUBSCRIPTION=350000
DEFAULT_CURRENCY_SYMBOL=SYP

# Sample Data (set to true for demo data)
ADD_SAMPLE_DATA=false
```

#### Volumes

The Docker setup creates persistent volumes for:
- `llanero_data`: Database files
- `llanero_backups`: Backup files
- `llanero_logs`: Application logs
- `llanero_uploads`: User uploads

#### Services

1. **llanero**: Main Flask application
2. **nginx**: Reverse proxy (optional, production profile)
3. **backup**: Automated backup service (optional, with-backup profile)

### Docker Helper Script Commands

The `docker-helper.sh` script provides convenient commands:

```bash
./docker-helper.sh setup        # Initial setup (copy env, build)
./docker-helper.sh start        # Start all services
./docker-helper.sh start-dev    # Start in development mode
./docker-helper.sh start-prod   # Start in production mode
./docker-helper.sh stop         # Stop all services
./docker-helper.sh restart      # Restart all services
./docker-helper.sh logs         # Show logs (all services)
./docker-helper.sh logs llanero # Show logs for specific service
./docker-helper.sh shell        # Open Flask shell
./docker-helper.sh bash         # Open bash shell in container
./docker-helper.sh backup       # Create manual backup
./docker-helper.sh restore file # Restore from backup
./docker-helper.sh reset-db     # Reset database (WARNING!)
./docker-helper.sh clean        # Remove all containers/volumes
./docker-helper.sh status       # Show service status
./docker-helper.sh test         # Run tests
```

### Manual Docker Commands

```bash
# View logs
docker-compose logs -f llanero

# Execute commands in container
docker-compose exec llanero flask shell

# Create a backup manually
docker-compose exec llanero python local_backup_cli.py

# Stop all services
docker-compose down

# Stop and remove volumes (WARNING: Deletes all data!)
docker-compose down -v

# Rebuild after code changes
docker-compose build --no-cache
docker-compose up -d
```

### Production Deployment with Docker

For production deployment:

1. **Update .env with production values:**
   - Generate a strong SECRET_KEY
   - Set FLASK_ENV=production
   - Configure proper database URL if using PostgreSQL
   - Set up email configuration if needed

2. **Use the production profile:**
   ```bash
   docker-compose --profile production up -d
   ```

3. **Set up SSL/TLS:**
   - Place SSL certificates in the nginx container
   - Update nginx.conf for HTTPS
   - Or use a reverse proxy like Traefik with Let's Encrypt

4. **Monitor the application:**
   ```bash
   # Check health
   docker-compose ps
   
   # View logs
   docker-compose logs -f
   
   # Monitor resources
   docker stats
   ```

### Troubleshooting Docker

1. **Database initialization issues:**
   ```bash
   # Remove the initialization marker and restart
   docker-compose exec llanero rm /app/instance/.initialized
   docker-compose restart llanero
   ```

2. **Permission issues:**
   ```bash
   # Fix permissions on volumes
   docker-compose exec -u root llanero chown -R llanero:llanero /app
   ```

3. **Port conflicts:**
   - Change the PORT in .env file
   - Or modify docker-compose.yml port mapping

---

*Ready to transform your library management with modern, efficient tools!* 📖✨
