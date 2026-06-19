@echo off
echo ============================================
echo  Multi-Modal Evidence Review — Setup + Run
echo ============================================

echo.
echo [1/3] Installing dependencies...
pip install -r requirements.txt

echo.
echo [2/3] Running evaluation on sample_claims.csv...
python evaluation/evaluator.py

echo.
echo [3/3] Running pipeline on claims.csv (test set)...
python src/pipeline.py

echo.
echo Done! Check:
echo   output.csv              — test set predictions (44 rows)
echo   evaluation/sample_output.csv  — sample set predictions (20 rows)
pause
