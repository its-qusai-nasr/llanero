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

---

*Ready to transform your library management with modern, efficient tools!* 📖✨
