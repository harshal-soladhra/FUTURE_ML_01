"""
Complete Sales Forecasting Dashboard - Flask Application
Replaces Power BI with Full Web-Based Dashboard
"""

from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import pickle
from datetime import datetime, timedelta
import json
import io
import base64
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns

app = Flask(__name__)

# Load the trained Prophet model
try:
    with open('sales_forecast_model.pkl', 'rb') as f:
        model = pickle.load(f)
    print("✅ Model loaded successfully!")
except Exception as e:
    print(f"❌ Error loading model: {e}")
    model = None

# Load all data
try:
    # Monthly sales data
    monthly_data = pd.read_excel('data/sales_data_complete.xlsx', sheet_name='Monthly_Sales')
    monthly_data['Date'] = pd.to_datetime(monthly_data['Date'])
    
    # Forecast data
    forecast_data = pd.read_excel('data/sales_data_complete.xlsx', sheet_name='Forecast')
    forecast_data['Date'] = pd.to_datetime(forecast_data['Date'])
    
    # Category analysis
    category_data = pd.read_excel('data/sales_data_complete.xlsx', sheet_name='Category_Analysis')
    category_data['Order Date'] = pd.to_datetime(category_data['Order Date'])
    
    # Region analysis
    region_data = pd.read_excel('data/sales_data_complete.xlsx', sheet_name='Region_Analysis')
    region_data['Order Date'] = pd.to_datetime(region_data['Order Date'])
    
    # Raw data
    raw_data = pd.read_excel('data/sales_data_complete.xlsx', sheet_name='Raw_Data')
    raw_data['Order Date'] = pd.to_datetime(raw_data['Order Date'])
    
    print("✅ All data loaded successfully!")
except Exception as e:
    print(f"❌ Error loading data: {e}")
    monthly_data = None
    forecast_data = None
    category_data = None
    region_data = None
    raw_data = None


@app.route('/')
def home():
    """Main dashboard page"""
    return render_template('dashboard.html')


@app.route('/forecast-page')
def forecast_page():
    """Dedicated forecast page"""
    return render_template('forecast.html')


@app.route('/analysis-page')
def analysis_page():
    """Detailed analysis page"""
    return render_template('analysis.html')


@app.route('/api/dashboard-stats', methods=['GET'])
def get_dashboard_stats():
    """Get all key statistics for dashboard"""
    try:
        if monthly_data is None or raw_data is None:
            return jsonify({'error': 'Data not loaded'}), 500
        
        # Calculate key metrics
        total_sales = monthly_data['Total_Sales'].sum()
        total_profit = monthly_data['Total_Profit'].sum()
        total_quantity = monthly_data['Total_Quantity'].sum()
        avg_monthly_sales = monthly_data['Total_Sales'].mean()
        avg_discount = monthly_data['Avg_Discount'].mean()
        
        # Profit margin
        profit_margin = (total_profit / total_sales) * 100 if total_sales > 0 else 0
        
        # Growth rate (last 3 months vs previous 3 months)
        recent_sales = monthly_data.tail(3)['Total_Sales'].mean()
        previous_sales = monthly_data.iloc[-6:-3]['Total_Sales'].mean()
        growth_rate = ((recent_sales - previous_sales) / previous_sales) * 100 if previous_sales > 0 else 0
        
        # Best and worst months
        max_sales_month = monthly_data.loc[monthly_data['Total_Sales'].idxmax()]
        min_sales_month = monthly_data.loc[monthly_data['Total_Sales'].idxmin()]
        
        # Category performance
        category_sales = raw_data.groupby('Category')['Sales'].sum().sort_values(ascending=False)
        top_category = category_sales.index[0]
        top_category_sales = category_sales.values[0]
        
        # Region performance
        region_sales = raw_data.groupby('Region')['Sales'].sum().sort_values(ascending=False)
        top_region = region_sales.index[0]
        top_region_sales = region_sales.values[0]
        
        # Recent trend (last 6 months)
        recent_trend = monthly_data.tail(6)['Total_Sales'].tolist()
        trend_direction = "up" if recent_trend[-1] > recent_trend[0] else "down"
        
        result = {
            'total_sales': round(total_sales, 2),
            'total_profit': round(total_profit, 2),
            'total_quantity': int(total_quantity),
            'avg_monthly_sales': round(avg_monthly_sales, 2),
            'avg_discount': round(avg_discount * 100, 2),
            'profit_margin': round(profit_margin, 2),
            'growth_rate': round(growth_rate, 2),
            'best_month': {
                'date': max_sales_month['Date'].strftime('%B %Y'),
                'sales': round(max_sales_month['Total_Sales'], 2)
            },
            'worst_month': {
                'date': min_sales_month['Date'].strftime('%B %Y'),
                'sales': round(min_sales_month['Total_Sales'], 2)
            },
            'top_category': {
                'name': top_category,
                'sales': round(top_category_sales, 2)
            },
            'top_region': {
                'name': top_region,
                'sales': round(top_region_sales, 2)
            },
            'data_points': len(monthly_data),
            'trend_direction': trend_direction,
            'date_range': {
                'start': monthly_data['Date'].min().strftime('%Y-%m-%d'),
                'end': monthly_data['Date'].max().strftime('%Y-%m-%d')
            }
        }
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/historical-data', methods=['GET'])
def get_historical_data():
    """Get historical sales data for charts"""
    try:
        if monthly_data is None:
            return jsonify({'error': 'Data not loaded'}), 500
        
        result = {
            'dates': monthly_data['Date'].dt.strftime('%Y-%m-%d').tolist(),
            'sales': monthly_data['Total_Sales'].round(2).tolist(),
            'profit': monthly_data['Total_Profit'].round(2).tolist(),
            'quantity': monthly_data['Total_Quantity'].tolist(),
            'moving_avg_3': monthly_data['Sales_MA_3'].fillna(0).round(2).tolist(),
            'moving_avg_6': monthly_data['Sales_MA_6'].fillna(0).round(2).tolist()
        }
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/category-analysis', methods=['GET'])
def get_category_analysis():
    """Get category-wise analysis"""
    try:
        if raw_data is None:
            return jsonify({'error': 'Data not loaded'}), 500
        
        # Aggregate by category
        category_agg = raw_data.groupby('Category').agg({
            'Sales': 'sum',
            'Profit': 'sum',
            'Quantity': 'sum'
        }).reset_index()
        
        category_agg = category_agg.sort_values('Sales', ascending=False)
        
        result = {
            'categories': category_agg['Category'].tolist(),
            'sales': category_agg['Sales'].round(2).tolist(),
            'profit': category_agg['Profit'].round(2).tolist(),
            'quantity': category_agg['Quantity'].tolist()
        }
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/region-analysis', methods=['GET'])
def get_region_analysis():
    """Get region-wise analysis"""
    try:
        if raw_data is None:
            return jsonify({'error': 'Data not loaded'}), 500
        
        # Aggregate by region
        region_agg = raw_data.groupby('Region').agg({
            'Sales': 'sum',
            'Profit': 'sum',
            'Quantity': 'sum'
        }).reset_index()
        
        region_agg = region_agg.sort_values('Sales', ascending=False)
        
        result = {
            'regions': region_agg['Region'].tolist(),
            'sales': region_agg['Sales'].round(2).tolist(),
            'profit': region_agg['Profit'].round(2).tolist(),
            'quantity': region_agg['Quantity'].tolist()
        }
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/monthly-performance', methods=['GET'])
def get_monthly_performance():
    """Get monthly performance data for table"""
    try:
        if monthly_data is None:
            return jsonify({'error': 'Data not loaded'}), 500
        
        # Get last 12 months
        recent_data = monthly_data.tail(12).copy()
        
        result = {
            'months': recent_data['Date'].dt.strftime('%B %Y').tolist(),
            'sales': recent_data['Total_Sales'].round(2).tolist(),
            'profit': recent_data['Total_Profit'].round(2).tolist(),
            'quantity': recent_data['Total_Quantity'].tolist(),
            'discount': (recent_data['Avg_Discount'] * 100).round(2).tolist()
        }
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/forecast', methods=['POST'])
def generate_forecast():
    """Generate sales forecast"""
    try:
        data = request.get_json()
        months_ahead = int(data.get('months', 12))
        
        if model is None:
            return jsonify({'error': 'Model not loaded'}), 500
        
        # Create future dataframe
        future = model.make_future_dataframe(periods=months_ahead, freq='M')
        
        # Generate forecast
        forecast = model.predict(future)
        
        # Get only future predictions
        last_historical_date = monthly_data['Date'].max()
        forecast_future = forecast[forecast['ds'] > last_historical_date].head(months_ahead)
        
        result = {
            'dates': forecast_future['ds'].dt.strftime('%Y-%m-%d').tolist(),
            'predictions': forecast_future['yhat'].round(2).tolist(),
            'lower_bound': forecast_future['yhat_lower'].round(2).tolist(),
            'upper_bound': forecast_future['yhat_upper'].round(2).tolist(),
            'months_ahead': months_ahead
        }
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/forecast-vs-actual', methods=['GET'])
def get_forecast_vs_actual():
    """Get forecast vs actual comparison"""
    try:
        if forecast_data is None:
            return jsonify({'error': 'Forecast data not loaded'}), 500
        
        # Separate historical and forecast
        historical = forecast_data[forecast_data['Data_Type'] == 'Historical'].copy()
        forecast = forecast_data[forecast_data['Data_Type'] == 'Forecast'].copy()
        
        result = {
            'historical': {
                'dates': historical['Date'].dt.strftime('%Y-%m-%d').tolist(),
                'actual': historical['Actual_Sales'].round(2).tolist()
            },
            'forecast': {
                'dates': forecast['Date'].dt.strftime('%Y-%m-%d').tolist(),
                'predicted': forecast['Predicted_Sales'].round(2).tolist(),
                'lower': forecast['Lower_Bound'].round(2).tolist(),
                'upper': forecast['Upper_Bound'].round(2).tolist()
            }
        }
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/subcategory-analysis', methods=['GET'])
def get_subcategory_analysis():
    """Get top subcategories"""
    try:
        if raw_data is None:
            return jsonify({'error': 'Data not loaded'}), 500
        
        # Top 10 subcategories
        subcategory_sales = raw_data.groupby('Sub-Category')['Sales'].sum().sort_values(ascending=False).head(10)
        
        result = {
            'subcategories': subcategory_sales.index.tolist(),
            'sales': subcategory_sales.round(2).tolist()
        }
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/segment-analysis', methods=['GET'])
def get_segment_analysis():
    """Get customer segment analysis"""
    try:
        if raw_data is None:
            return jsonify({'error': 'Data not loaded'}), 500
        
        segment_agg = raw_data.groupby('Segment').agg({
            'Sales': 'sum',
            'Profit': 'sum'
        }).reset_index()
        
        result = {
            'segments': segment_agg['Segment'].tolist(),
            'sales': segment_agg['Sales'].round(2).tolist(),
            'profit': segment_agg['Profit'].round(2).tolist()
        }
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/export-report', methods=['GET'])
def export_report():
    """Export analysis report as CSV"""
    try:
        if monthly_data is None:
            return jsonify({'error': 'Data not loaded'}), 500
        
        # Create comprehensive report
        output = io.StringIO()
        
        # Write summary statistics
        output.write("SALES FORECASTING REPORT\n")
        output.write("="*50 + "\n\n")
        output.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        # Monthly data
        monthly_data.to_csv(output, index=False)
        
        csv_data = output.getvalue()
        output.close()
        
        return jsonify({
            'data': csv_data,
            'filename': f'sales_report_{datetime.now().strftime("%Y%m%d")}.csv'
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    status = {
        'status': 'healthy',
        'model_loaded': model is not None,
        'data_loaded': monthly_data is not None,
        'timestamp': datetime.now().isoformat()
    }
    return jsonify(status)


if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 SALES FORECASTING DASHBOARD")
    print("="*60)
    print("📊 Main Dashboard: http://127.0.0.1:5000")
    print("🔮 Forecast Page: http://127.0.0.1:5000/forecast-page")
    print("📈 Analysis Page: http://127.0.0.1:5000/analysis-page")
    print("\n🔌 API Endpoints Available:")
    print("   • GET  /api/dashboard-stats")
    print("   • GET  /api/historical-data")
    print("   • GET  /api/category-analysis")
    print("   • GET  /api/region-analysis")
    print("   • POST /api/forecast")
    print("   • GET  /api/forecast-vs-actual")
    print("   • GET  /health")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)