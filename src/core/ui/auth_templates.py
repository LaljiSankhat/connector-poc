from __future__ import annotations

def get_email_entry_page(
    client_id: str,
    redirect_uri: str,
    state: str,
    response_type: str,
    scope: str | None = None,
    error: str | None = None,
) -> str:
    error_banner = ""
    if error:
        error_banner = f"""
        <div class="error-banner animate-shake">
            <svg class="error-icon" xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>
            <span>{error}</span>
        </div>
        """

    scope_val = scope or ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Verify Access | Custom GPT Gate</title>
    <link href="https://fonts.googleapis.com/css2?family=Cabinet+Grotesk:wght@800&family=Outfit:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-color: #05070f;
            --card-bg: rgba(10, 15, 30, 0.6);
            --border-color: rgba(255, 255, 255, 0.08);
            --accent-glow: radial-gradient(circle at 50% -20%, rgba(99, 102, 241, 0.25), transparent 70%);
            --text-primary: #f3f4f6;
            --text-secondary: #9ca3af;
            --primary-gradient: linear-gradient(135deg, #6366f1, #4f46e5);
            --primary-hover: linear-gradient(135deg, #818cf8, #6366f1);
        }}

        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}

        body {{
            font-family: 'Outfit', -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: var(--bg-color);
            background-image: var(--accent-glow);
            color: var(--text-primary);
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            padding: 24px;
            overflow-x: hidden;
        }}

        /* Subtle animated background mesh */
        body::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background-image: radial-gradient(rgba(255, 255, 255, 0.02) 1px, transparent 1px);
            background-size: 24px 24px;
            pointer-events: none;
            z-index: 0;
        }}

        .card {{
            background: var(--card-bg);
            backdrop-filter: blur(24px);
            -webkit-backdrop-filter: blur(24px);
            border: 1px solid var(--border-color);
            border-radius: 28px;
            padding: 48px 40px;
            max-width: 460px;
            width: 100%;
            box-shadow: 0 30px 60px -15px rgba(0, 0, 0, 0.8), 
                        0 0 50px -10px rgba(99, 102, 241, 0.15);
            position: relative;
            z-index: 1;
            animation: cardAppear 0.6s cubic-bezier(0.16, 1, 0.3, 1);
            overflow: hidden;
        }}

        /* Card glow reflection */
        .card::before {{
            content: '';
            position: absolute;
            top: -1px;
            left: -1px;
            right: -1px;
            height: 100px;
            background: linear-gradient(to bottom, rgba(99, 102, 241, 0.15), transparent);
            border-radius: 28px 28px 0 0;
            pointer-events: none;
        }}

        @keyframes cardAppear {{
            from {{ opacity: 0; transform: translateY(24px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}

        .badge-container {{
            display: flex;
            justify-content: center;
            margin-bottom: 24px;
        }}

        .badge {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: rgba(99, 102, 241, 0.1);
            border: 1px solid rgba(99, 102, 241, 0.2);
            color: #818cf8;
            font-size: 11px;
            font-weight: 600;
            padding: 6px 16px;
            border-radius: 100px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}

        .badge svg {{
            animation: pulse 2s infinite;
        }}

        @keyframes pulse {{
            0%, 100% {{ opacity: 0.6; transform: scale(0.95); }}
            50% {{ opacity: 1; transform: scale(1.05); }}
        }}

        h2 {{
            font-family: 'Cabinet Grotesk', sans-serif;
            font-size: 32px;
            font-weight: 800;
            margin-bottom: 12px;
            text-align: center;
            color: #ffffff;
            letter-spacing: -0.5px;
            line-height: 1.15;
        }}

        p.subtitle {{
            font-size: 14px;
            color: var(--text-secondary);
            line-height: 1.6;
            margin-bottom: 32px;
            text-align: center;
            font-weight: 300;
        }}

        .error-banner {{
            display: flex;
            align-items: center;
            gap: 12px;
            background: rgba(239, 68, 68, 0.08);
            border: 1px solid rgba(239, 68, 68, 0.25);
            color: #f87171;
            padding: 14px 18px;
            border-radius: 16px;
            font-size: 13px;
            margin-bottom: 28px;
            line-height: 1.4;
        }}

        .error-icon {{
            flex-shrink: 0;
            color: #ef4444;
        }}

        .animate-shake {{
            animation: shake 0.35s ease-in-out;
        }}

        @keyframes shake {{
            0%, 100% {{ transform: translateX(0); }}
            20%, 60% {{ transform: translateX(-6px); }}
            40%, 80% {{ transform: translateX(6px); }}
        }}

        .form-group {{
            margin-bottom: 28px;
            text-align: left;
        }}

        label {{
            display: block;
            font-size: 12px;
            font-weight: 600;
            color: #d1d5db;
            margin-bottom: 10px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        input[type="email"] {{
            width: 100%;
            background: rgba(0, 0, 0, 0.4);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 14px;
            padding: 16px 18px;
            font-size: 16px;
            color: #ffffff;
            outline: none;
            transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
            font-family: inherit;
        }}

        input[type="email"]:focus {{
            border-color: #6366f1;
            box-shadow: 0 0 0 4px rgba(99, 102, 241, 0.15);
            background: rgba(0, 0, 0, 0.6);
        }}

        input::placeholder {{
            color: #4b5563;
        }}

        .btn {{
            width: 100%;
            background: var(--primary-gradient);
            color: #ffffff;
            font-weight: 600;
            font-size: 16px;
            padding: 16px;
            border-radius: 14px;
            border: none;
            cursor: pointer;
            transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
            box-shadow: 0 10px 25px -5px rgba(99, 102, 241, 0.3);
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            font-family: inherit;
        }}

        .btn:hover {{
            background: var(--primary-hover);
            transform: translateY(-2px);
            box-shadow: 0 15px 30px -5px rgba(99, 102, 241, 0.45);
        }}

        .btn:active {{
            transform: translateY(0);
        }}

        .footer-text {{
            font-size: 11px;
            color: #4b5563;
            margin-top: 36px;
            text-align: center;
            letter-spacing: 0.5px;
            text-transform: uppercase;
        }}
    </style>
</head>
<body>
    <div class="card">
        <div class="badge-container">
            <div class="badge">
                <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>
                Step 1 of 2: Email Verification
            </div>
        </div>
        
        <h2>Access Gated</h2>
        <p class="subtitle">Enter your email address to verify your account authorization before proceeding.</p>

        {error_banner}

        <form action="/oauth/authorize" method="POST">
            <input type="hidden" name="client_id" value="{client_id}">
            <input type="hidden" name="redirect_uri" value="{redirect_uri}">
            <input type="hidden" name="state" value="{state}">
            <input type="hidden" name="response_type" value="{response_type}">
            <input type="hidden" name="scope" value="{scope_val}">

            <div class="form-group">
                <label for="email">Work Email Address</label>
                <input type="email" id="email" name="email" placeholder="name@domain.com" required autofocus autocomplete="email">
            </div>

            <button type="submit" class="btn">
                <span>Continue & Verify</span>
                <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
            </button>
        </form>

        <div class="footer-text">Protected by Custom GPT OAuth Security Gate</div>
    </div>
</body>
</html>"""


def get_provider_select_page(
    email: str,
    custom_token: str,
    chatgpt_state: str,
    redirect_uri: str,
    client_id: str,
    response_type: str,
    scope: str | None = None,
    chatgpt_redirect_uri: str | None = None,
) -> str:
    import base64
    import json
    
    # We will build the redirect params for the chosen provider.
    # When Gmail or Outlook is clicked, we'll redirect back to /auth/custom/callback
    # passing the provider value inside the state or in a direct link.
    # To keep things robust, we'll link to:
    #   /auth/custom/callback?code=<custom_token>&state=<encoded_state_with_provider>
    
    def make_provider_link(provider: str, tenant: str | None = None) -> str:
        orig_params = {
            "provider": provider,
            "response_type": response_type,
            "client_id": client_id,
            "redirect_uri": chatgpt_redirect_uri or redirect_uri,
            "state": chatgpt_state,
            "scope": scope,
        }
        if tenant:
            orig_params["tenant"] = tenant
        encoded_state = base64.urlsafe_b64encode(json.dumps(orig_params).encode()).decode()
        return f"/auth/custom/callback?code={custom_token}&state={encoded_state}"

    gmail_link = make_provider_link("google")
    outlook_link = make_provider_link("microsoft", tenant="consumers")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Select Account | Custom GPT Gate</title>
    <link href="https://fonts.googleapis.com/css2?family=Cabinet+Grotesk:wght@800&family=Outfit:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-color: #05070f;
            --card-bg: rgba(10, 15, 30, 0.6);
            --border-color: rgba(255, 255, 255, 0.08);
            --accent-glow: radial-gradient(circle at 50% -20%, rgba(16, 185, 129, 0.15), transparent 70%);
            --text-primary: #f3f4f6;
            --text-secondary: #9ca3af;
        }}

        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}

        body {{
            font-family: 'Outfit', -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: var(--bg-color);
            background-image: var(--accent-glow);
            color: var(--text-primary);
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            padding: 24px;
            overflow-x: hidden;
        }}

        body::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background-image: radial-gradient(rgba(255, 255, 255, 0.02) 1px, transparent 1px);
            background-size: 24px 24px;
            pointer-events: none;
            z-index: 0;
        }}

        .card {{
            background: var(--card-bg);
            backdrop-filter: blur(24px);
            -webkit-backdrop-filter: blur(24px);
            border: 1px solid var(--border-color);
            border-radius: 28px;
            padding: 48px 40px;
            max-width: 480px;
            width: 100%;
            box-shadow: 0 30px 60px -15px rgba(0, 0, 0, 0.8), 
                        0 0 50px -10px rgba(16, 185, 129, 0.1);
            position: relative;
            z-index: 1;
            animation: cardAppear 0.6s cubic-bezier(0.16, 1, 0.3, 1);
            overflow: hidden;
        }}

        .card::before {{
            content: '';
            position: absolute;
            top: -1px;
            left: -1px;
            right: -1px;
            height: 100px;
            background: linear-gradient(to bottom, rgba(16, 185, 129, 0.1), transparent);
            border-radius: 28px 28px 0 0;
            pointer-events: none;
        }}

        @keyframes cardAppear {{
            from {{ opacity: 0; transform: translateY(24px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}

        .badge-container {{
            display: flex;
            justify-content: center;
            margin-bottom: 24px;
        }}

        .badge {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: rgba(16, 185, 129, 0.1);
            border: 1px solid rgba(16, 185, 129, 0.2);
            color: #34d399;
            font-size: 11px;
            font-weight: 600;
            padding: 6px 16px;
            border-radius: 100px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}

        h2 {{
            font-family: 'Cabinet Grotesk', sans-serif;
            font-size: 32px;
            font-weight: 800;
            margin-bottom: 12px;
            text-align: center;
            color: #ffffff;
            letter-spacing: -0.5px;
            line-height: 1.15;
        }}

        p.subtitle {{
            font-size: 14px;
            color: var(--text-secondary);
            line-height: 1.6;
            margin-bottom: 32px;
            text-align: center;
            font-weight: 300;
        }}

        .email-display {{
            color: #34d399;
            font-weight: 600;
        }}

        .provider-list {{
            display: flex;
            flex-direction: column;
            gap: 18px;
        }}

        .provider-btn {{
            display: flex;
            align-items: center;
            gap: 20px;
            background: rgba(255, 255, 255, 0.02);
            border: 1px solid rgba(255, 255, 255, 0.06);
            border-radius: 20px;
            padding: 20px;
            text-decoration: none;
            color: #ffffff;
            transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
            position: relative;
            overflow: hidden;
            text-align: left;
        }}

        .provider-btn::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: linear-gradient(135deg, rgba(255, 255, 255, 0.03), transparent);
            opacity: 0;
            transition: opacity 0.25s ease;
        }}

        .provider-btn:hover::before {{
            opacity: 1;
        }}

        .provider-btn:hover {{
            background: rgba(255, 255, 255, 0.04);
            transform: translateY(-3px);
            box-shadow: 0 12px 30px -5px rgba(0, 0, 0, 0.5);
        }}

        .provider-btn.google:hover {{
            border-color: rgba(234, 67, 53, 0.4);
            box-shadow: 0 10px 30px -5px rgba(234, 67, 53, 0.15);
        }}

        .provider-btn.outlook:hover {{
            border-color: rgba(0, 120, 212, 0.4);
            box-shadow: 0 10px 30px -5px rgba(0, 120, 212, 0.15);
        }}

        .icon-container {{
            width: 52px;
            height: 52px;
            border-radius: 14px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.08);
            transition: all 0.25s ease;
        }}

        .google .icon-container {{
            background: rgba(234, 67, 53, 0.06);
            border-color: rgba(234, 67, 53, 0.15);
        }}

        .outlook .icon-container {{
            background: rgba(0, 120, 212, 0.06);
            border-color: rgba(0, 120, 212, 0.15);
        }}

        .google:hover .icon-container {{
            background: rgba(234, 67, 53, 0.12);
            border-color: rgba(234, 67, 53, 0.3);
            transform: scale(1.05);
        }}

        .outlook:hover .icon-container {{
            background: rgba(0, 120, 212, 0.12);
            border-color: rgba(0, 120, 212, 0.3);
            transform: scale(1.05);
        }}

        .btn-text {{
            flex-grow: 1;
        }}

        .btn-title {{
            font-size: 17px;
            font-weight: 600;
            margin-bottom: 4px;
            color: #ffffff;
            display: flex;
            align-items: center;
            gap: 6px;
        }}

        .btn-desc {{
            font-size: 13px;
            color: var(--text-secondary);
            line-height: 1.4;
            font-weight: 300;
        }}

        .arrow-icon {{
            color: #4b5563;
            transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
        }}

        .provider-btn:hover .arrow-icon {{
            color: #ffffff;
            transform: translateX(4px);
        }}

        .footer-text {{
            font-size: 11px;
            color: #4b5563;
            margin-top: 36px;
            text-align: center;
            letter-spacing: 0.5px;
            text-transform: uppercase;
        }}
    </style>
</head>
<body>
    <div class="card">
        <div class="badge-container">
            <div class="badge">
                <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"></polyline></svg>
                Step 2 of 2: Access Verified
            </div>
        </div>
        
        <h2>Select Provider</h2>
        <p class="subtitle">Email <span class="email-display">{email}</span> is authorized. Choose the account you wish to link.</p>

        <div class="provider-list">
            <a href="{gmail_link}" class="provider-btn google">
                <div class="icon-container">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path d="M20 4H4C2.9 4 2 4.9 2 6V18C2 19.1 2.9 20 4 20H20C21.1 20 22 19.1 22 18V6C22 4.9 21.1 4 20 4Z" stroke="#EA4335" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M22 6L12 13L2 6" stroke="#EA4335" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>
                </div>
                <div class="btn-text">
                    <div class="btn-title">Google Gmail</div>
                    <div class="btn-desc">Connect and sync your G Suite or personal Google Mail.</div>
                </div>
                <svg class="arrow-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
            </a>

            <a href="{outlook_link}" class="provider-btn outlook">
                <div class="icon-container">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path d="M16 12C16 14.2091 14.2091 16 12 16C9.79086 16 8 14.2091 8 12C8 9.79086 9.79086 8 12 8C14.2091 8 16 9.79086 16 12Z" stroke="#0078D4" stroke-width="2"/>
                        <rect x="2" y="4" width="20" height="16" rx="3" stroke="#0078D4" stroke-width="2"/>
                    </svg>
                </div>
                <div class="btn-text">
                    <div class="btn-title">Microsoft Outlook</div>
                    <div class="btn-desc">Connect and sync your Outlook, Office 365, or Exchange mail.</div>
                </div>
                <svg class="arrow-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
            </a>
        </div>

        <div class="footer-text">Secure end-to-end OAuth 2.0 Integration</div>
    </div>
</body>
</html>"""
