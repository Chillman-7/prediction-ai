from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from typing import Optional
import openai
import os
import json
from dotenv import load_dotenv
from datetime import datetime
import re
import traceback

# ==================== CONFIGURATION ====================

# Load environment variables
load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

# Startup banner
print("\n" + "=" * 70)
print("🚀 PruPredict AI Backend - OpenAI Edition")
print("=" * 70)

# Check OpenAI API key
if openai.api_key:
    print("✅ OpenAI API Key configured successfully")
    print(f"   API Key: {openai.api_key[:10]}...{openai.api_key[-4:]}")
else:
    print("❌ WARNING: OPENAI_API_KEY not found in .env file!")
    print("   Please add: OPENAI_API_KEY=your-key-here")

# Initialize FastAPI
app = FastAPI(
    title="PruPredict AI",
    description="AI-powered insurance claim prediction system using OpenAI GPT-4",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load policy data
POLICY_DATA = {}
try:
    with open('policy_data.json', 'r', encoding='utf-8') as f:
        POLICY_DATA = json.load(f)
    print("✅ Policy data loaded successfully")
    print(f"   Policies available: {list(POLICY_DATA.get('policies', {}).keys())}")
except FileNotFoundError:
    print("❌ ERROR: policy_data.json not found!")
    print("   Please create policy_data.json in the backend folder")
except json.JSONDecodeError as e:
    print(f"❌ ERROR: Invalid JSON in policy_data.json: {e}")
except Exception as e:
    print(f"❌ ERROR loading policy data: {e}")

print("=" * 70 + "\n")

# ==================== DATA MODELS ====================

class ClaimInput(BaseModel):
    """Input model for claim prediction with validation"""
    policy_number: str = Field(..., min_length=5, max_length=50, description="Policy number (e.g., PRU-BASIC-123456)")
    patient_name: str = Field(..., min_length=2, max_length=100, description="Patient full name")
    diagnosis: str = Field(..., min_length=2, max_length=200, description="Medical diagnosis or condition")
    treatment_type: str = Field(..., min_length=2, max_length=200, description="Type of treatment received")
    hospital_name: str = Field(..., min_length=2, max_length=200, description="Hospital or clinic name")
    claim_amount: float = Field(..., gt=0, le=1000000, description="Claim amount in USD (must be positive)")
    date_of_service: str = Field(..., description="Date of service (YYYY-MM-DD format)")
    
    @validator('claim_amount')
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError('Claim amount must be greater than 0')
        if v > 1000000:
            raise ValueError('Claim amount exceeds maximum limit')
        return round(v, 2)
    
    @validator('date_of_service')
    def validate_date(cls, v):
        try:
            datetime.strptime(v, '%Y-%m-%d')
            return v
        except ValueError:
            raise ValueError('Date must be in YYYY-MM-DD format')

class PredictionResult(BaseModel):
    """Output model for prediction result"""
    claim_id: str
    approval_probability: float
    status: str
    estimated_payout: float
    reasoning: str
    confidence_level: str
    processing_time: float
    policy_info: dict

# ==================== HELPER FUNCTIONS ====================

def get_policy_type(policy_number: str) -> str:
    """
    Extract policy type from policy number
    
    Examples:
        PRU-PREMIUM-123 → PRU-PREMIUM
        PRU-BASIC-456 → PRU-BASIC
        BASIC-789 → PRU-BASIC
        XYZ-123 → PRU-BASIC (default)
    """
    policy_upper = policy_number.upper()
    
    if "PREMIUM" in policy_upper:
        return "PRU-PREMIUM"
    elif "BASIC" in policy_upper:
        return "PRU-BASIC"
    else:
        # Default to BASIC
        return "PRU-BASIC"

def calculate_basic_payout(claim_amount: float, policy: dict) -> float:
    """
    Calculate basic payout using policy rules
    
    Formula: (claim_amount - deductible) × (1 - copay_percentage/100)
    """
    try:
        deductible = policy.get('deductible', 0)
        copay_pct = policy.get('copay_percentage', 0)
        coverage_limit = policy.get('coverage_limit', 0)
        
        # Apply deductible
        amount_after_deductible = max(0, claim_amount - deductible)
        
        # Apply copay
        payout = amount_after_deductible * (1 - copay_pct / 100)
        
        # Cap at coverage limit
        payout = min(payout, coverage_limit)
        
        return max(0, round(payout, 2))
    except Exception as e:
        print(f"Error calculating payout: {e}")
        return 0

def predict_claim_with_openai(claim_data: ClaimInput) -> dict:
    """
    Use OpenAI GPT-4 to predict claim approval
    
    Returns:
        dict with keys: approval_probability, status, estimated_payout, reasoning, confidence_level
    """
    
    # Get policy details
    policy_type = get_policy_type(claim_data.policy_number)
    policy = POLICY_DATA.get("policies", {}).get(policy_type)
    
    if not policy:
        raise ValueError(f"Policy type '{policy_type}' not found in policy data")
    
    # Calculate basic payout for reference
    basic_payout = calculate_basic_payout(claim_data.claim_amount, policy)
    
    # Build comprehensive prompt
    prompt = f"""You are a senior insurance claims analyst at Prudential with 15 years of experience.

CLAIM DETAILS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Policy Type: {policy['name']}
Patient: {claim_data.patient_name}
Diagnosis: {claim_data.diagnosis}
Treatment: {claim_data.treatment_type}
Hospital: {claim_data.hospital_name}
Claim Amount: ${claim_data.claim_amount:,.2f}
Date of Service: {claim_data.date_of_service}

POLICY COVERAGE:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Maximum Coverage: ${policy['coverage_limit']:,}
Deductible: ${policy['deductible']:,}
Copay: {policy['copay_percentage']}%
Covered Conditions: {', '.join(policy['covered_conditions'])}
Exclusions: {', '.join(policy['exclusions'])}

ANALYSIS TASK:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Analyze this claim and determine:
1. Is the diagnosis covered under this policy?
2. Is the diagnosis explicitly excluded?
3. Is the claim amount reasonable for this treatment?
4. What is the approval probability (0-100)?
5. What is the estimated payout after deductible and copay?

CALCULATION RULES:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Payout = (claim_amount - deductible) × (1 - copay_percentage/100)
• If payout is negative, set to 0
• Cap payout at coverage_limit
• Basic calculated payout: ${basic_payout:,.2f}

DECISION CRITERIA:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Diagnosis in covered list + not excluded → 80-95% approval
• Diagnosis in exclusions → 5-20% approval
• Diagnosis unclear/not mentioned → 40-60% approval
• Amount unreasonably high → reduce probability by 10-20%

STATUS MAPPING:
• >70% probability → "LIKELY_APPROVED"
• 30-70% probability → "UNCERTAIN"
• <30% probability → "LIKELY_REJECTED"

CONFIDENCE LEVEL:
• Clear covered condition + reasonable amount → "HIGH"
• Some ambiguity → "MEDIUM"
• Unclear or borderline case → "LOW"

OUTPUT FORMAT:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Return ONLY a valid JSON object (no markdown, no code blocks, no extra text):

{{
    "approval_probability": 85,
    "status": "LIKELY_APPROVED",
    "estimated_payout": {basic_payout},
    "reasoning": "Provide a clear 2-3 sentence explanation of your decision, mentioning key factors like coverage status, deductible impact, and any concerns.",
    "confidence_level": "HIGH"
}}

IMPORTANT: Return ONLY the JSON object. No markdown formatting, no ```json``` blocks, just the raw JSON.
"""
    
    try:
        print(f"🤖 Calling OpenAI GPT-4 for claim analysis...")
        print(f"   Patient: {claim_data.patient_name}")
        print(f"   Diagnosis: {claim_data.diagnosis}")
        print(f"   Amount: ${claim_data.claim_amount:,.2f}")
        
        # Call OpenAI GPT-4
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert insurance claims analyst. Always return valid JSON only, no markdown."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.3,
            max_tokens=800
        )
        
        # Extract response
        content = response.choices[0].message.content.strip()
        print(f"📥 Received response from OpenAI ({len(content)} chars)")
        
        # Clean up response - remove markdown code blocks
        content = re.sub(r'```json\s*', '', content)
        content = re.sub(r'```\s*', '', content)
        content = content.strip()
        
        # Extract JSON object
        json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content, re.DOTALL)
        if json_match:
            content = json_match.group()
        
        # Parse JSON
        result = json.loads(content)
        
        # Validate required fields
        required_fields = ['approval_probability', 'status', 'estimated_payout', 'reasoning', 'confidence_level']
        missing_fields = [field for field in required_fields if field not in result]
        
        if missing_fields:
            raise ValueError(f"Missing required fields in AI response: {missing_fields}")
        
        # Validate and normalize values
        result['approval_probability'] = max(0, min(100, float(result['approval_probability'])))
        result['estimated_payout'] = max(0, float(result['estimated_payout']))
        
        if result['status'] not in ['LIKELY_APPROVED', 'UNCERTAIN', 'LIKELY_REJECTED']:
            result['status'] = 'UNCERTAIN'
        
        if result['confidence_level'] not in ['HIGH', 'MEDIUM', 'LOW']:
            result['confidence_level'] = 'MEDIUM'
        
        print(f"✅ Analysis complete:")
        print(f"   Status: {result['status']}")
        print(f"   Probability: {result['approval_probability']}%")
        print(f"   Payout: ${result['estimated_payout']:,.2f}")
        
        return result
        
    except json.JSONDecodeError as e:
        print(f"❌ JSON parsing error: {e}")
        print(f"   Raw response: {content[:300]}...")
        raise ValueError(f"Failed to parse AI response as JSON: {str(e)}")
        
    except Exception as e:
        print(f"❌ OpenAI error: {e}")
        traceback.print_exc()
        raise ValueError(f"OpenAI prediction failed: {str(e)}")

# ==================== API ENDPOINTS ====================

@app.get("/")
def root():
    """Root endpoint - Service information"""
    return {
        "service": "PruPredict AI",
        "version": "2.0.0",
        "status": "operational",
        "ai_provider": "OpenAI GPT-4",
        "api_configured": bool(openai.api_key),
        "policies_loaded": len(POLICY_DATA.get("policies", {})),
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "predict": "/api/predict-claim",
            "policies": "/api/policies"
        }
    }

@app.get("/health")
def health_check():
    """Detailed health check"""
    return {
        "status": "healthy" if openai.api_key and POLICY_DATA else "degraded",
        "timestamp": datetime.now().isoformat(),
        "checks": {
            "openai_api_key": bool(openai.api_key),
            "policy_data_loaded": bool(POLICY_DATA),
            "policies_count": len(POLICY_DATA.get("policies", {}))
        },
        "ai_provider": "OpenAI GPT-4",
        "policy_types": list(POLICY_DATA.get("policies", {}).keys())
    }

@app.post("/api/predict-claim", response_model=PredictionResult)
async def predict_claim_endpoint(claim: ClaimInput):
    """
    Main prediction endpoint
    
    Analyzes insurance claim and returns:
    - Approval probability (0-100%)
    - Status (LIKELY_APPROVED, UNCERTAIN, LIKELY_REJECTED)
    - Estimated payout amount
    - Detailed reasoning
    - Confidence level (HIGH, MEDIUM, LOW)
    """
    
    start_time = datetime.now()
    
    try:
        print("\n" + "=" * 70)
        print(f"📋 NEW CLAIM REQUEST - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 70)
        
        # Validate API configuration
        if not openai.api_key:
            raise HTTPException(
                status_code=500,
                detail="OpenAI API key not configured. Please add OPENAI_API_KEY to .env file."
            )
        
        if not POLICY_DATA or not POLICY_DATA.get("policies"):
            raise HTTPException(
                status_code=500,
                detail="Policy data not loaded. Please check policy_data.json file."
            )
        
        # Generate unique claim ID
        claim_id = f"CLM-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        print(f"Claim ID: {claim_id}")
        print(f"Policy: {claim.policy_number}")
        print(f"Patient: {claim.patient_name}")
        
        # Get policy info
        policy_type = get_policy_type(claim.policy_number)
        policy = POLICY_DATA["policies"][policy_type]
        
        # Get prediction from OpenAI
        prediction = predict_claim_with_openai(claim)
        
        # Calculate processing time
        processing_time = (datetime.now() - start_time).total_seconds()
        print(f"⏱️  Total processing time: {processing_time:.2f}s")
        print("=" * 70 + "\n")
        
        # Build response
        return PredictionResult(
            claim_id=claim_id,
            approval_probability=round(prediction['approval_probability'], 2),
            status=prediction['status'],
            estimated_payout=round(prediction['estimated_payout'], 2),
            reasoning=prediction['reasoning'],
            confidence_level=prediction['confidence_level'],
            processing_time=round(processing_time, 2),
            policy_info={
                "policy_type": policy_type,
                "policy_name": policy['name'],
                "coverage_limit": policy['coverage_limit'],
                "deductible": policy['deductible'],
                "copay_percentage": policy['copay_percentage']
            }
        )
        
    except HTTPException:
        raise
    except ValueError as e:
        print(f"❌ Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.get("/api/policies")
def get_policies():
    """Get all available policy types and details"""
    if not POLICY_DATA or not POLICY_DATA.get("policies"):
        raise HTTPException(
            status_code=500,
            detail="Policy data not available"
        )
    
    return {
        "success": True,
        "count": len(POLICY_DATA["policies"]),
        "policies": POLICY_DATA["policies"]
    }

# ==================== ERROR HANDLERS ====================

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    print(f"❌ Unhandled exception: {exc}")
    traceback.print_exc()
    return {
        "error": "Internal server error",
        "detail": str(exc),
        "timestamp": datetime.now().isoformat()
    }

# ==================== STARTUP/SHUTDOWN ====================

@app.on_event("startup")
async def startup_event():
    """Run on server startup"""
    print("\n✅ Server startup complete")
    print(f"   Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"   Ready to accept requests\n")

@app.on_event("shutdown")
async def shutdown_event():
    """Run on server shutdown"""
    print("\n👋 Server shutting down...")
    print(f"   Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

# ==================== RUN SERVER ====================

if __name__ == "__main__":
    import uvicorn
    
    # Get port from environment variable (for Render deployment)
    port = int(os.getenv("PORT", 8000))
    
    print("\n" + "=" * 70)
    print("🌐 Starting PruPredict AI Server...")
    print("🤖 AI Provider: OpenAI GPT-4")
    print("=" * 70)
    print(f"🔌 Port: {port}")
    print("📚 API Documentation: /docs")
    print("🏥 Health Check: /health")
    print("=" * 70)
    print("\n⌨️  Press CTRL+C to stop the server\n")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info",
        access_log=True
    )