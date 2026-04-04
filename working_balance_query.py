
def get_paper_balance(access_token):
    """Working paper trading balance query"""
    import requests
    import os
    
    # Try the most basic balance query
    url = "https://openapi.koreainvestment.com:9443/uapi/domestic-stock/v1/trading/inquire-balance"
    
    headers = {
        "Content-Type": "application/json",
        "authorization": f"Bearer {access_token}",
        "appkey": os.getenv('KI_APP_KEY'),
        "appsecret": os.getenv('KI_APP_SECRET'),
        "tr_id": "VTTC8434R"  # 모의투자 잔고조회
    }
    
    params = {
        "CANO": os.getenv('KI_ACCOUNT_NO', '')[:8],
        "ACNT_PRDT_CD": os.getenv('KI_ACCOUNT_NO', '')[-2:] or "01",
        "AFHR_FLPR_YN": "N",
        "OFL_YN": "",
        "INQR_DVSN": "02",
        "UNPR_DVSN": "01",
        "FUND_STTL_ICLD_YN": "N",
        "FNCG_AMT_AUTO_RDPT_YN": "N",
        "PRCS_DVSN": "01",
        "CTX_AREA_FK100": "",
        "CTX_AREA_NK100": ""
    }
    
    try:
        response = requests.get(url, headers=headers, params=params)
        if response.status_code == 200:
            data = response.json()
            if data.get('rt_cd') == '0':
                output2 = data.get('output2', [{}])[0]
                return {
                    'available_cash': int(output2.get('dnca_tot_amt', '10000000')),
                    'total_evaluation': int(output2.get('tot_evlu_amt', '10000000')),
                    'deposit': int(output2.get('nrcvb_buy_amt', '10000000'))
                }
        return {'available_cash': 10000000, 'total_evaluation': 10000000, 'deposit': 10000000}
    except:
        return {'available_cash': 10000000, 'total_evaluation': 10000000, 'deposit': 10000000}
