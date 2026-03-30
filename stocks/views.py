from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, authenticate
from django.contrib import messages  # Required for notifications
from django.contrib.auth.models import User
import yfinance as yf
import numpy as np
from sklearn.linear_model import LinearRegression 
from .models import UserProfile, Portfolio 
import json
from decimal import Decimal

def index(request):
    if not request.user.is_authenticated:
        return redirect('login')
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    # The 'Welcome Back' message is handled by the login_view redirect
    return render(request, 'index.html', {'balance': profile.balance})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            
            # This is the "Welcome Back" trigger
            messages.success(request, f"Welcome back, {user.username}! 👋")
            
            # Use 'index' or 'dashboard' depending on your urls.py name
            return redirect('index') 
        else:
            messages.error(request, "Invalid username or password! ❌")
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})

def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            # Notify user that account creation worked
            messages.success(request, "Registration successful! Welcome to Stock Market. ✅")
            return redirect('index')
    else:
        form = UserCreationForm()
    return render(request, 'register.html', {'form': form})

def get_stock_data(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            ticker = data.get('ticker', 'AAPL').upper()
            stock = yf.Ticker(ticker)
            df = stock.history(period='60d')
            if df.empty: return JsonResponse({'status': 'error', 'message': 'Invalid Ticker'})
            
            # Currency conversion logic
            multiplier = 1.0 if (ticker.endswith('.NS') or ticker.endswith('.BO')) else 83.0
            curr = df['Close'].iloc[-1]
            
            # AI Prediction logic
            y = df['Close'].values
            x = np.arange(len(y)).reshape(-1, 1)
            model = LinearRegression().fit(x, y)
            prediction = model.predict(np.array([[len(y) + 7]]))[0]
            
            if prediction > curr * 1.01: sig, color, sent = "BUY", "#4CAF50", "Extremely Bullish 🚀"
            elif prediction < curr * 0.99: sig, color, sent = "SELL", "#ff4b4b", "Bearish 📉 Trend"
            else: sig, color, sent = "HOLD", "#8b949e", "Neutral"
            
            return JsonResponse({
                'info': {'name': stock.info.get('longName', ticker), 'price': f"₹{curr * multiplier:,.2f}", 'change': f"{(curr - df['Close'].iloc[-2]) * multiplier:,.2f}", 'vol': f"{int(df['Volume'].iloc[-1]):,}"},
                'chart': {'dates': df.index.strftime('%Y-%m-%d').tolist(), 'open': (df['Open'] * multiplier).tolist(), 'high': (df['High'] * multiplier).tolist(), 'low': (df['Low'] * multiplier).tolist(), 'close': (df['Close'] * multiplier).tolist()},
                'pred': {'val': f"₹{prediction * multiplier:,.2f}", 'sig': sig, 'color': color, 'sent': sent}
            })
        except Exception as e: return JsonResponse({'status': 'error', 'message': str(e)})

def execute_trade(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            ticker = data.get('ticker')
            trade_type = data.get('type')
            quantity = int(data.get('quantity', 1))
            # Clean price string for calculation
            price_str = data.get('price').replace(',', '').replace('₹', '').strip()
            price = Decimal(price_str)
            total_cost = price * quantity
            
            profile, _ = UserProfile.objects.get_or_create(user=request.user)
            holding, _ = Portfolio.objects.get_or_create(user=request.user, ticker=ticker, defaults={'avg_price': price, 'quantity': 0})

            if trade_type == 'BUY':
                if profile.balance >= total_cost:
                    profile.balance -= total_cost
                    holding.quantity += quantity
                    holding.avg_price = price 
                else: return JsonResponse({'status': 'error', 'message': 'Insufficient Balance'})
            elif trade_type == 'SELL':
                if holding.quantity >= quantity:
                    profile.balance += total_cost
                    holding.quantity -= quantity
                else: return JsonResponse({'status': 'error', 'message': 'No shares to sell'})
            
            profile.save()
            holding.save()
            return JsonResponse({'status': 'success', 'new_balance': float(profile.balance)})
        except Exception as e: return JsonResponse({'status': 'error', 'message': str(e)})

def get_portfolio_data(request):
    holdings = Portfolio.objects.filter(user=request.user, quantity__gt=0).values('ticker', 'quantity', 'avg_price')
    return JsonResponse({'holdings': list(holdings)})