export PATH="$HOME/.local/bin:$PATH"
cd ~/szl_ops55/v27s
{
echo "--- nanolize locate+build retry $(date -u +%H:%M:%SZ)"
which nanolize || echo NANOLIZE_NOT_ON_PATH
nanolize --version 2>&1 || echo NANOLIZE_VERSION_FAILED
nanolize build szl_receipt_verify.py -o szl-receipt-verify-native 2>&1 && echo NANOLIZE_BUILD_OK || echo NANOLIZE_BUILD_FAILED_DISCLOSED
ls -la
if [ -x szl-receipt-verify-native ]; then ./szl-receipt-verify-native manifest.json verify_results_native.json && echo NATIVE_SELFTEST_OK; else echo native absent; fi
sha256sum szl_receipt_verify.py verify_results.json verify_results_native.json manifest.json run.log 2>/dev/null
echo "v27s box retry done $(date -u +%H:%M:%SZ)"
} >> run.log 2>&1
tail -30 run.log
