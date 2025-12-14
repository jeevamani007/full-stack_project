// ==========================================
// Optimized Frontend JavaScript
// ==========================================

(function () {
  'use strict';

  // ==========================================
  // CONFIGURATION & CONSTANTS
  // ==========================================
  
  const FALLBACK_ORIGIN = `${window.location.protocol}//${window.location.host}/`;
  const API_BASE = document.body?.dataset.apiBase || FALLBACK_ORIGIN;
  
  // Page loader timing - use window.pageLoadStartTime if set, otherwise use current time
  const pageLoadStartTime = window.pageLoadStartTime || (typeof performance !== 'undefined' && performance.timing 
    ? performance.timing.navigationStart 
    : Date.now());
  const MIN_LOADER_TIME = 1200; // Minimum time to show loader (ms) - ensures user sees it
  
  const ENDPOINTS = {
    REGISTER: '/api/register',
    LOGIN: '/auth/login',
    VERIFY_OTP: '/auth/verify-otp',
    CHAT: '/chat',
    STREAM: '/stream',
    LOGIN_URL: 'https://www.tnesevai.tn.gov.in/',
    CERTIFICATE_APPLY: '/api/certificate/apply',
    CERTIFICATE_STATUS: '/api/certificate/status',
    CERTIFICATE_GALLERY: '/api/user/certificates/gallery'
  };

  const DISTRICTS = [
    'Chennai', 'Coimbatore', 'Madurai', 'Tiruchirappalli', 'Salem', 
    'Tirunelveli', 'Erode', 'Vellore', 'Thanjavur', 'Dindigul', 
    'Kanchipuram', 'Tiruppur'
  ];

  const TALUKS = {
    Chennai: ['Tondiarpet', 'Royapuram', 'Perambur', 'Egmore', 'Anna Nagar'],
    Coimbatore: ['Coimbatore North', 'Coimbatore South', 'Sulur', 'Pollachi'],
    Madurai: ['Madurai North', 'Madurai South', 'Melur', 'Usilampatti'],
    Tiruchirappalli: ['Tiruchirappalli', 'Srirangam', 'Lalgudi'],
    Salem: ['Salem', 'Attur', 'Mettur'],
    Tirunelveli: ['Tirunelveli', 'Palayamkottai', 'Ambasamudram'],
    Erode: ['Erode', 'Bhavani', 'Gobichettipalayam'],
    Vellore: ['Vellore', 'Ranipet', 'Arakkonam'],
    Thanjavur: ['Thanjavur', 'Kumbakonam', 'Pattukkottai'],
    Dindigul: ['Dindigul', 'Palani', 'Oddanchatram'],
    Kanchipuram: ['Kanchipuram', 'Sriperumbudur', 'Uthiramerur'],
    Tiruppur: ['Tiruppur', 'Dharapuram', 'Kangeyam']
  };

  // ==========================================
  // UTILITY FUNCTIONS
  // ==========================================

  const buildApiUrl = (path) => {
    try {
      return new URL(path.replace(/^\//, ''), API_BASE).toString();
    } catch {
      return path;
    }
  };

  // Debounce function for input handlers
  const debounce = (func, wait) => {
    let timeout;
    return function executedFunction(...args) {
      const later = () => {
        clearTimeout(timeout);
        func(...args);
      };
      clearTimeout(timeout);
      timeout = setTimeout(later, wait);
    };
  };

  // Cache DOM elements
  const domCache = new Map();
  const getElement = (selector) => {
    if (!domCache.has(selector)) {
      domCache.set(selector, document.querySelector(selector));
    }
    return domCache.get(selector);
  };

  const getElements = (selector) => {
    // Always get fresh elements for dynamic content
    return document.querySelectorAll(selector);
  };

  // Storage helper with error handling
  const storage = {
    get: (key) => {
      try {
        return sessionStorage.getItem(key) || localStorage.getItem(key);
      } catch {
        return null;
      }
    },
    set: (key, value) => {
      try {
        sessionStorage.setItem(key, value);
        localStorage.setItem(key, value);
      } catch (e) {
        console.warn('Storage unavailable:', e);
      }
    },
    remove: (key) => {
      try {
        sessionStorage.removeItem(key);
        localStorage.removeItem(key);
      } catch (e) {
        console.warn('Storage removal failed:', e);
      }
    }
  };

  // ==========================================
  // INITIALIZATION
  // ==========================================

  // Global event delegation for certificate buttons (works on all pages)
  // This ensures buttons work even if page loads dynamically
  (function setupCertificateButtons() {
    let isHandling = false;
    
    function handleCertificateClick(e) {
      if (isHandling) return;
      
      // Check if clicked element or its parent has data-apply-cert
      let btn = e.target;
      
      // If clicked on button text or child, find the button
      while (btn && btn !== document.body) {
        if (btn.hasAttribute && btn.hasAttribute('data-apply-cert')) {
          isHandling = true;
          e.preventDefault();
          e.stopPropagation();
          e.stopImmediatePropagation();
          
          const certType = btn.getAttribute('data-apply-cert');
          console.log('Global handler: Certificate button clicked:', certType);
          
          if (certType) {
            // Use replace to prevent back button issues
            window.location.replace(`/certificate/apply/${certType}`);
          }
          
          return false;
        }
        btn = btn.parentElement;
      }
    }
    
    // Attach to document for event delegation (capture phase)
    document.addEventListener('click', handleCertificateClick, true);
  })();

  document.addEventListener('DOMContentLoaded', () => {
    try {
      // Ensure loader is visible - FORCE visibility first
      const loader = document.getElementById('page-loader');
      if (loader) {
        // Force visibility with highest priority
        loader.style.cssText = 'position: fixed !important; inset: 0 !important; background: linear-gradient(135deg, #FFFFFF 0%, #FAFAFA 100%) !important; display: flex !important; align-items: center !important; justify-content: center !important; z-index: 99999 !important; opacity: 1 !important; visibility: visible !important;';
        loader.classList.remove('hidden');
        
        // Double ensure it's visible
        setTimeout(() => {
          if (loader && loader.parentNode) {
            loader.style.opacity = '1';
            loader.style.visibility = 'visible';
            loader.style.display = 'flex';
          }
        }, 50);
      }
      
      // Start hide timer - loader will hide after minimum time
      hidePageLoader();
      
      // Direct button handlers - ensure they work
      function setupApplyButtons() {
        try {
          const applyButtons = document.querySelectorAll('[data-apply-cert]');
          applyButtons.forEach((btn) => {
            // Remove any existing onclick
            btn.onclick = null;
            
            // Add new click handler
            btn.addEventListener('click', function(e) {
              e.preventDefault();
              e.stopPropagation();
              e.stopImmediatePropagation();
              
              const certType = this.getAttribute('data-apply-cert');
              console.log('Button clicked, certificate type:', certType);
              
              if (certType) {
                // Immediate redirect
                window.location.replace(`/certificate/apply/${certType}`);
              }
              
              return false;
            }, true);
          });
          
          console.log(`Set up ${applyButtons.length} certificate apply buttons`);
        } catch (error) {
          console.error('Error setting up apply buttons:', error);
        }
      }
      
      // Setup buttons immediately and also after a short delay
      setupApplyButtons();
      setTimeout(setupApplyButtons, 500);
      
      // Initialize all components with error handling
      try {
        initSmoothScroll();
      } catch (e) { console.error('initSmoothScroll error:', e); }
      
      try {
        initLoginPanel();
      } catch (e) { console.error('initLoginPanel error:', e); }
      
      try {
        initRegistrationForm();
      } catch (e) { console.error('initRegistrationForm error:', e); }
      
      try {
        initStream();
      } catch (e) { console.error('initStream error:', e); }
      
      try {
        initChat();
      } catch (e) { console.error('initChat error:', e); }
      
      try {
        initProfile();
      } catch (e) { console.error('initProfile error:', e); }
      
      try {
        initCertificatesPage();
      } catch (e) { console.error('initCertificatesPage error:', e); }
      
      try {
        initCertificateApply();
      } catch (e) { console.error('initCertificateApply error:', e); }
      
      try {
        initCertificateDashboard();
      } catch (e) { console.error('initCertificateDashboard error:', e); }
      
    } catch (error) {
      console.error('Error during DOMContentLoaded:', error);
      // Ensure loader is hidden even on error
      hidePageLoader();
    }
  });

  // Hide loader when page is fully loaded (only if not already hiding)
  window.addEventListener('load', () => {
    if (!loaderHiding) {
      hidePageLoader();
    }
  });
  
  // Fallback: Force hide loader after 5 seconds maximum (safety net)
  setTimeout(() => {
    const loader = document.getElementById('page-loader');
    if (loader && !loader.classList.contains('hidden')) {
      loader.classList.add('hidden');
      setTimeout(() => {
        if (loader && loader.parentNode) {
          loader.remove();
        }
      }, 500);
      loaderHiding = false; // Reset flag
    }
  }, 5000);

  // ==========================================
  // PAGE LOADER
  // ==========================================

  // Track if loader is already being hidden to prevent multiple calls
  let loaderHiding = false;
  
  function hidePageLoader() {
    // Prevent multiple hide calls
    if (loaderHiding) return;
    
    const loader = document.getElementById('page-loader');
    if (!loader) return;
    
    // Ensure loader is visible first
    loader.style.opacity = '1';
    loader.style.visibility = 'visible';
    loader.style.display = 'flex';
    loader.classList.remove('hidden');
    
    // Mark as hiding to prevent duplicate calls
    loaderHiding = true;
    
    // Calculate elapsed time from page load start
    const now = Date.now();
    const elapsed = now - pageLoadStartTime;
    const remainingTime = Math.max(0, MIN_LOADER_TIME - elapsed);
    
    // Hide loader after remaining time (or immediately if already past minimum)
    setTimeout(() => {
      const loaderEl = document.getElementById('page-loader');
      if (loaderEl && !loaderEl.classList.contains('hidden')) {
        loaderEl.classList.add('hidden');
        // Remove from DOM after animation completes (smooth fade out)
        setTimeout(() => {
          if (loaderEl && loaderEl.parentNode) {
            loaderEl.remove();
          }
        }, 500);
      }
      loaderHiding = false; // Reset flag after hiding completes
    }, remainingTime);
  }
  
  // Ensure loader is visible immediately when script loads - FORCE visibility
  (function() {
    const loader = document.getElementById('page-loader');
    if (loader) {
      // Force visibility with inline styles and !important-level specificity
      loader.style.cssText = 'position: fixed !important; inset: 0 !important; background: linear-gradient(135deg, #FFFFFF 0%, #FAFAFA 100%) !important; display: flex !important; align-items: center !important; justify-content: center !important; z-index: 99999 !important; opacity: 1 !important; visibility: visible !important;';
      loader.classList.remove('hidden');
      // Double-check it's visible
      setTimeout(() => {
        if (loader) {
          loader.style.opacity = '1';
          loader.style.visibility = 'visible';
          loader.style.display = 'flex';
        }
      }, 100);
    }
  })();

  // ==========================================
  // SMOOTH SCROLL
  // ==========================================

  function initSmoothScroll() {
    getElements('[data-scroll-target]').forEach((button) => {
      button.addEventListener('click', () => {
        const selector = button.getAttribute('data-scroll-target');
        const target = selector ? getElement(selector) : null;
        target?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
    });
  }

  // ==========================================
  // LOGIN PANEL
  // ==========================================

  function initLoginPanel() {
    const form = getElement('[data-login-form]');
    if (!form) return;

    const elements = {
      loginLabel: form.querySelector('[data-login-label]'),
      loginIdInput: form.querySelector('[name="loginId"]'),
      emailInput: form.querySelector('[name="email"]'),
      passwordInput: form.querySelector('[name="password"]'),
      otpBlock: form.querySelector('[data-login-otp-block]'),
      otpInput: form.querySelector('[name="otp"]'),
      sendBtn: form.querySelector('[data-login-send]'),
      verifyBtn: form.querySelector('[data-login-verify]'),
      statusEl: getElement('[data-login-status]')
    };

    let currentMode = 'Citizen';
    let otpRequested = false;
    let loginSessionId = null;

    // OTP input validation with debounce
    if (elements.otpInput) {
      elements.otpInput.addEventListener('input', debounce(() => {
        elements.otpInput.value = elements.otpInput.value.replace(/\D/g, '').slice(0, 6);
      }, 100));
    }

    // Mode toggle
    getElements('[data-login-mode]').forEach((btn) => {
      btn.addEventListener('click', () => {
        currentMode = btn.getAttribute('data-login-mode') || 'Citizen';
        if (elements.loginLabel) {
          elements.loginLabel.textContent = `${currentMode} User ID`;
        }
        getElements('[data-login-mode]').forEach((t) => 
          t.classList.toggle('active', t === btn)
        );
      });
    });

    const setStatus = (message, state = 'muted') => {
      if (!elements.statusEl) return;
      elements.statusEl.textContent = message;
      elements.statusEl.dataset.state = state;
    };

    const getCredentials = () => ({
      loginId: elements.loginIdInput?.value.trim() || '',
      email: elements.emailInput?.value.trim() || '',
      password: elements.passwordInput?.value || '',
      otp: elements.otpInput?.value.trim() || ''
    });

    const validateLoginFields = () => {
      const { loginId, email, password } = getCredentials();
      
      if (!loginId || loginId.length < 4) {
        setStatus('Enter valid User ID (min 4 chars)', 'error');
        return false;
      }
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        setStatus('Enter valid email address', 'error');
        return false;
      }
      if (!password || password.length < 8) {
        setStatus('Password must be 8+ characters', 'error');
        return false;
      }
      return true;
    };

    const requestOtp = async () => {
      if (!validateLoginFields()) return;
      
      elements.sendBtn.disabled = true;
      setStatus('Verifying and sending OTP…', 'muted');
      
      const { loginId, email, password } = getCredentials();
      
      try {
        const response = await fetch(buildApiUrl(ENDPOINTS.LOGIN), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ login_id: loginId, email, password })
        });
        
        const data = await response.json();
        
        if (!response.ok) {
          throw new Error(data.detail || 'OTP request failed');
        }
        
        loginSessionId = data.login_id || loginSessionId;
        otpRequested = true;
        
        elements.otpBlock?.classList.remove('hidden');
        elements.verifyBtn.disabled = false;
        setStatus(data.message || 'OTP sent successfully', 'success');
        elements.otpInput?.focus();
        
      } catch (error) {
        setStatus(error.message, 'error');
      } finally {
        elements.sendBtn.disabled = false;
      }
    };

    const verifyOtp = async () => {
      if (!otpRequested || !loginSessionId) {
        setStatus('Request OTP first', 'error');
        return;
      }
      
      const { otp } = getCredentials();
      if (!otp || otp.length < 4) {
        setStatus('Enter 6-digit OTP', 'error');
        return;
      }
      
      elements.verifyBtn.disabled = true;
      setStatus('Verifying OTP…', 'muted');
      
      try {
        const response = await fetch(buildApiUrl(ENDPOINTS.VERIFY_OTP), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ login_id: loginSessionId, otp })
        });
        
        const data = await response.json();
        
        if (!response.ok) {
          throw new Error(data.detail || 'Invalid OTP');
        }
        
        setStatus('OTP verified! Redirecting to certificate services…', 'success');
        
        // Store login success in session
        const currentLoginId = loginSessionId || elements.loginIdInput?.value.trim() || '';
        storage.set('otpVerified', 'true');
        storage.set('loginId', currentLoginId);
        
        otpRequested = false;
        loginSessionId = null;
        
        setTimeout(() => {
          window.location.href = '/certificates';
        }, 800);
        
      } catch (error) {
        setStatus(error.message, 'error');
      } finally {
        elements.verifyBtn.disabled = false;
      }
    };

    elements.sendBtn?.addEventListener('click', requestOtp);
    elements.verifyBtn?.addEventListener('click', verifyOtp);
  }

  // ==========================================
  // REGISTRATION FORM
  // ==========================================

  function initRegistrationForm() {
    const overlay = getElement('[data-registration-overlay]');
    const form = getElement('[data-registration-form]');
    if (!overlay || !form) return;

    const elements = {
      districtSelect: form.querySelector('#district'),
      talukSelect: form.querySelector('#taluk'),
      captchaDisplay: form.querySelector('[data-captcha-display]'),
      captchaInput: form.querySelector('#captcha'),
      refreshBtn: form.querySelector('[data-captcha-refresh]'),
      submitStatus: form.querySelector('[data-submit-status]'),
      submitButton: form.querySelector('[data-submit-text]') || form.querySelector('.submit-btn')
    };

    let captchaCode = '';

    // Populate districts once
    DISTRICTS.forEach((district) => {
      const option = document.createElement('option');
      option.value = district;
      option.textContent = district;
      elements.districtSelect?.appendChild(option);
    });

    // District change handler
    elements.districtSelect?.addEventListener('change', () => {
      const district = elements.districtSelect.value;
      elements.talukSelect.innerHTML = '<option value="">Select Taluk</option>';
      elements.talukSelect.disabled = !district;
      
      if (district && TALUKS[district]) {
        TALUKS[district].forEach((taluk) => {
          const option = document.createElement('option');
          option.value = taluk;
          option.textContent = taluk;
          elements.talukSelect.appendChild(option);
        });
      }
    });

    // Captcha refresh
    elements.refreshBtn?.addEventListener('click', () => {
      captchaCode = generateCaptcha();
      if (elements.captchaDisplay) {
        elements.captchaDisplay.textContent = captchaCode;
      }
    });

    // Clear errors on input (debounced)
    const clearFieldError = debounce((fieldName) => {
      const input = form.querySelector(`[name="${fieldName}"]`);
      const errorNode = form.querySelector(`[data-error="${fieldName}"]`);
      input?.classList.remove('error');
      if (errorNode) errorNode.textContent = '';
    }, 200);

    Array.from(form.elements).forEach((field) => {
      if (field instanceof HTMLInputElement || field instanceof HTMLSelectElement) {
        field.addEventListener('input', () => clearFieldError(field.name));
      }
    });

    // Form submission
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      
      const values = getFormValues(form);
      const errors = validateForm(values, captchaCode);
      
      showErrors(errors, form);
      if (Object.keys(errors).length > 0) return;

      elements.submitStatus?.classList.remove('success', 'error', 'hidden');
      if (elements.submitStatus) elements.submitStatus.textContent = 'Submitting...';
      if (elements.submitButton) {
        elements.submitButton.disabled = true;
        elements.submitButton.textContent = 'Submitting... / சமர்ப்பிக்கிறது...';
      }

      const payload = {
        full_name: values.fullName,
        date_of_birth: values.dateOfBirth || null,  // Optional field
        district: values.district,
        taluk: values.taluk,
        email: values.email || null,
        mobile_number: values.mobileNumber,
        aadhar_no: values.aadharNo,
        login_id: values.loginId,
        password: values.password,
        registration_id: values.registrationId || null
      };

      try {
        const response = await fetch(buildApiUrl(ENDPOINTS.REGISTER), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });

        const data = await response.json();
        
        if (!response.ok) {
          throw new Error(data.detail || 'Registration failed');
        }

        const userData = normalizeUser(data.user);
        if (userData) {
          storage.set('registeredUser', JSON.stringify(userData));
        }

        elements.submitStatus?.classList.add('success');
        if (elements.submitStatus) {
          elements.submitStatus.textContent = 'Success! Redirecting...';
        }
        
        setTimeout(() => {
          closeModal();
          window.location.href = '/profile';
        }, 800);
        
      } catch (error) {
        elements.submitStatus?.classList.add('error');
        if (elements.submitStatus) {
          elements.submitStatus.textContent = error.message;
        }
      } finally {
        if (elements.submitButton) {
          elements.submitButton.disabled = false;
          elements.submitButton.textContent = 'Submit Registration';
        }
      }
    });

    // Modal controls
    const openModal = () => {
      form.reset();
      elements.talukSelect.innerHTML = '<option value="">Select Taluk</option>';
      elements.talukSelect.disabled = true;
      clearErrors(form);
      elements.submitStatus?.classList.add('hidden');
      captchaCode = generateCaptcha();
      if (elements.captchaDisplay) {
        elements.captchaDisplay.textContent = captchaCode;
      }
      overlay.classList.remove('hidden');
      requestAnimationFrame(() => overlay.classList.add('visible'));
    };

    const closeModal = () => {
      overlay.classList.remove('visible');
      setTimeout(() => overlay.classList.add('hidden'), 150);
    };

    getElements('[data-open-registration]').forEach((btn) => 
      btn.addEventListener('click', openModal)
    );
    
    getElements('[data-close-registration]').forEach((btn) => 
      btn.addEventListener('click', closeModal)
    );

    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) closeModal();
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !overlay.classList.contains('hidden')) {
        closeModal();
      }
    });
  }

  // Form helper functions
  function getFormValues(form) {
    return {
      fullName: form.fullName?.value.trim() || '',
      dateOfBirth: form.dateOfBirth?.value.trim() || '',
      district: form.district?.value.trim() || '',
      taluk: form.taluk?.value.trim() || '',
      email: form.email?.value.trim() || '',
      mobileNumber: form.mobileNumber?.value.trim() || '',
      aadharNo: form.aadharNo?.value.trim() || '',
      loginId: form.loginId?.value.trim() || '',
      password: form.password?.value || '',
      confirmPassword: form.confirmPassword?.value || '',
      captcha: form.captcha?.value.trim() || '',
      registrationId: form.registrationId?.value.trim() || ''
    };
  }

  function validateForm(values, captchaCode) {
    const errors = {};

    if (!values.fullName) errors.fullName = 'Full name required';
    
    // Validate date of birth format if provided (optional field)
    if (values.dateOfBirth) {
      // Accept DD-MM-YYYY or YYYY-MM-DD format
      const datePattern1 = /^\d{2}-\d{2}-\d{4}$/;  // DD-MM-YYYY
      const datePattern2 = /^\d{4}-\d{2}-\d{2}$/;  // YYYY-MM-DD
      if (!datePattern1.test(values.dateOfBirth) && !datePattern2.test(values.dateOfBirth)) {
        errors.dateOfBirth = 'Invalid date format. Use DD-MM-YYYY (e.g., 15-01-1990)';
      }
    }
    
    if (!values.district) errors.district = 'Select district';
    if (!values.taluk) errors.taluk = 'Select taluk';
    
    if (!values.mobileNumber) {
      errors.mobileNumber = 'Mobile required';
    } else if (!/^\d{10}$/.test(values.mobileNumber)) {
      errors.mobileNumber = 'Invalid 10-digit number';
    }
    
    if (values.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) {
      errors.email = 'Invalid email';
    }
    
    if (!values.aadharNo) {
      errors.aadharNo = 'Aadhar required';
    } else if (!/^\d{12}$/.test(values.aadharNo)) {
      errors.aadharNo = 'Invalid 12-digit Aadhar';
    }
    
    if (!values.loginId) {
      errors.loginId = 'Login ID required';
    } else if (values.loginId.length < 4) {
      errors.loginId = 'Min 4 characters';
    }
    
    if (!values.password) {
      errors.password = 'Password required';
    } else if (values.password.length < 8) {
      errors.password = 'Min 8 characters';
    }
    
    if (values.password !== values.confirmPassword) {
      errors.confirmPassword = 'Passwords mismatch';
    }
    
    if (!values.captcha) {
      errors.captcha = 'Captcha required';
    } else if (values.captcha.toUpperCase() !== captchaCode.toUpperCase()) {
      errors.captcha = 'Captcha mismatch';
    }

    return errors;
  }

  function showErrors(errors, form) {
    form.querySelectorAll('.field-error').forEach((node) => {
      node.textContent = '';
    });
    
    Object.entries(errors).forEach(([field, message]) => {
      const input = form.querySelector(`[name="${field}"]`);
      const errorNode = form.querySelector(`[data-error="${field}"]`);
      input?.classList.add('error');
      if (errorNode) errorNode.textContent = message;
    });
  }

  function clearErrors(form) {
    Array.from(form.elements).forEach((field) => {
      if (field instanceof HTMLInputElement || field instanceof HTMLSelectElement) {
        field.classList.remove('error');
      }
    });
    form.querySelectorAll('.field-error').forEach((node) => {
      node.textContent = '';
    });
  }

  function generateCaptcha() {
    const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
    return Array.from({ length: 5 }, () => 
      chars[Math.floor(Math.random() * chars.length)]
    ).join('');
  }

  function normalizeUser(user) {
    if (!user || typeof user !== 'object') return null;
    
    const required = ['id', 'full_name', 'login_id'];
    if (!required.every((key) => key in user)) return null;

    return {
      id: Number(user.id),
      registration_id: user.registration_id || null,
      full_name: user.full_name,
      district: user.district || '',
      taluk: user.taluk || '',
      email: user.email || '',
      mobile_number: user.mobile_number || '',
      login_id: user.login_id,
      is_verified: Boolean(user.is_verified),
      created_at: user.created_at || new Date().toISOString()
    };
  }

  // ==========================================
  // STREAM (SSE)
  // ==========================================

  function initStream() {
    const statusEl = getElement('[data-stream-status]');
    const currentEl = getElement('[data-stream-current]');
    const listEl = getElement('[data-stream-list]');
    if (!statusEl || !currentEl || !listEl) return;

    const entries = [];
    let source;
    let reconnectDelay = 1000;
    const maxReconnectDelay = 30000;

    const setStatus = (status) => {
      statusEl.textContent = status;
      statusEl.className = `status-pill ${status}`;
    };

    const renderEntries = () => {
      if (entries.length === 0) {
        listEl.innerHTML = '<div class="stream-item placeholder">No updates yet.</div>';
        return;
      }
      
      const fragment = document.createDocumentFragment();
      entries.forEach((text) => {
        const div = document.createElement('div');
        div.className = 'stream-item';
        div.textContent = text;
        fragment.appendChild(div);
      });
      listEl.innerHTML = '';
      listEl.appendChild(fragment);
    };

    const connect = () => {
      if (source) source.close();
      
      setStatus('connecting');
      currentEl.textContent = 'Connecting…';
      
      source = new EventSource(buildApiUrl(ENDPOINTS.STREAM));
      
      source.onopen = () => {
        setStatus('connected');
        reconnectDelay = 1000; // Reset delay on successful connection
      };
      
      source.onmessage = (event) => {
        const text = event.data?.trim();
        if (!text || text === '[DONE]') return;
        
        currentEl.textContent = text;
        entries.unshift(text);
        if (entries.length > 30) entries.pop();
        renderEntries();
      };
      
      source.onerror = () => {
        setStatus('error');
        currentEl.textContent = `Reconnecting in ${reconnectDelay/1000}s…`;
        source.close();
        
        setTimeout(connect, reconnectDelay);
        reconnectDelay = Math.min(reconnectDelay * 2, maxReconnectDelay);
      };
    };

    connect();
  }

  // ==========================================
  // CHAT
  // ==========================================

  function initChat() {
    const panel = getElement('[data-chat-panel]');
    if (!panel) return;

    const windowEl = panel.querySelector('[data-chat-window]');
    const inputEl = panel.querySelector('[data-chat-input]');
    const sendButton = panel.querySelector('[data-chat-send]');
    const errorEl = panel.querySelector('[data-chat-error]');
    if (!windowEl || !inputEl || !sendButton) return;

    const INITIAL_GREETING = 'Vanakkam! I am the e-Sevai virtual assistant. Ask about registration, login, documents or certificates.';
    const messages = [{ role: 'assistant', content: INITIAL_GREETING }];
    let isSending = false;

    const appendMessage = (role, content) => {
      const bubble = document.createElement('div');
      bubble.className = `chat-bubble ${role}`;
      bubble.textContent = content;
      windowEl.appendChild(bubble);
      windowEl.scrollTop = windowEl.scrollHeight;
    };

    const setError = (message) => {
      if (message) {
        errorEl.textContent = message;
        errorEl.classList.remove('hidden');
      } else {
        errorEl.textContent = '';
        errorEl.classList.add('hidden');
      }
    };

    const sendMessage = async () => {
      const text = inputEl.value.trim();
      if (!text || isSending) return;

      setError('');
      appendMessage('user', text);
      messages.push({ role: 'user', content: text });
      inputEl.value = '';
      
      isSending = true;
      const defaultLabel = sendButton.textContent;
      sendButton.textContent = 'Sending… / அனுப்புகிறது…';
      sendButton.disabled = true;

      const typingBubble = document.createElement('div');
      typingBubble.className = 'chat-bubble assistant typing';
      typingBubble.textContent = 'Typing…';
      typingBubble.id = 'typing-indicator-' + Date.now(); // Unique ID for safety
      windowEl.appendChild(typingBubble);
      windowEl.scrollTop = windowEl.scrollHeight;

      // Create AbortController for timeout
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 30000); // 30 second timeout

      try {
        const response = await fetch(buildApiUrl(ENDPOINTS.CHAT), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            message: text,
            history: messages.slice(-6)
          }),
          signal: controller.signal
        });

        clearTimeout(timeoutId);

        if (!response.ok) {
          let errorMessage = 'Assistant unavailable';
          try {
            const errorData = await response.json();
            errorMessage = errorData.detail || errorData.message || errorMessage;
          } catch {
            // If JSON parsing fails, use status text
            errorMessage = response.statusText || errorMessage;
          }
          throw new Error(errorMessage);
        }

        const data = await response.json();
        
        if (!data || !data.reply) {
          throw new Error('Empty response from server');
        }

        // Remove typing bubble safely
        const typingEl = windowEl.querySelector('.typing');
        if (typingEl) {
          typingEl.remove();
        }
        
        appendMessage('assistant', data.reply);
        messages.push({ role: 'assistant', content: data.reply });
        
      } catch (error) {
        clearTimeout(timeoutId);
        
        // Remove typing bubble safely
        const typingEl = windowEl.querySelector('.typing');
        if (typingEl) {
          typingEl.remove();
        }
        
        // Handle different error types
        let errorMessage = 'Unable to connect to assistant';
        if (error.name === 'AbortError') {
          errorMessage = 'Request timed out. Please try again. / கோரிக்கை நேரம் முடிந்தது. மீண்டும் முயற்சிக்கவும்.';
        } else if (error.message) {
          errorMessage = error.message;
        }
        
        setError(errorMessage);
        console.error('Chat error:', error);
      } finally {
        isSending = false;
        sendButton.textContent = defaultLabel;
        sendButton.disabled = false;
      }
    };

    sendButton.addEventListener('click', sendMessage);
    inputEl.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
      }
    });
  }

  // ==========================================
  // PROFILE
  // ==========================================

  function initProfile() {
    if (document.body.dataset.page !== 'profile') return;
    
    const container = getElement('[data-profile-container]');
    const emptyState = getElement('[data-profile-empty]');
    const badge = getElement('[data-profile-badge]');
    const clearBtn = getElement('[data-profile-clear]');
    
    if (!container || !emptyState || !badge) return;

    const stored = storage.get('registeredUser');
    
    if (!stored) {
      emptyState.classList.remove('hidden');
      container.classList.add('hidden');
      return;
    }

    let user;
    try {
      user = normalizeUser(JSON.parse(stored));
    } catch {
      console.warn('Corrupted user data');
    }

    if (!user) {
      emptyState.classList.remove('hidden');
      container.classList.add('hidden');
      return;
    }

    renderProfile(user, container, badge);
    emptyState.classList.add('hidden');
    container.classList.remove('hidden');

    clearBtn?.addEventListener('click', () => {
      storage.remove('registeredUser');
      window.location.reload();
    });
  }

  function renderProfile(user, container, badge) {
    const formatted = {
      user_code: user.registration_id || `TN-${String(user.id).padStart(6, '0')}`,
      full_name: user.full_name,
      login_id: user.login_id,
      mobile_number: user.mobile_number || '—',
      email: user.email || '—',
      district: user.district || '—',
      taluk: user.taluk || '—',
      created_at: formatDate(user.created_at),
      status_text: user.is_verified ? 'Verified' : 'Pending',
      registration_id: user.registration_id || `REG-${String(user.id).padStart(6, '0')}`,
      validity_text: user.is_verified ? 'Active' : 'Pending'
    };

    Object.entries(formatted).forEach(([key, value]) => {
      const node = container.querySelector(`[data-profile-field="${key}"]`);
      if (node) node.textContent = value;
    });

    badge.textContent = user.is_verified ? 'Verified' : 'Pending';
    badge.classList.toggle('verified', user.is_verified);
  }

  function formatDate(value) {
    if (!value) return '—';
    const date = new Date(value);
    if (isNaN(date.getTime())) return value;
    
    return date.toLocaleString('en-IN', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  // ==========================================
  // CERTIFICATES PAGE
  // ==========================================

  function initCertificatesPage() {
    // Button clicks are handled by global event delegation above
    // This function can be used for other certificate page specific initialization

    // Start New Application button
    const startBtn = getElement('[data-start-application]');
    if (startBtn) {
      startBtn.addEventListener('click', () => {
        // Scroll to certificate cards
        const cardsSection = getElement('.cert-cards-section');
        if (cardsSection) {
          cardsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    }

    // Track Application - now redirects to dashboard
    // Dashboard will show all applications for logged in user

    const infoModal = getElement('#info-modal');
    const infoModalBody = document.getElementById('info-modal-body');
    const closeModalBtn = infoModal?.querySelector('[data-close-info]');

    const getTemplateHtml = (templateId) => {
      const template = document.getElementById(templateId);
      if (!template) return '';
      return template.innerHTML || '';
    };

    const infoContent = {
      documents: getTemplateHtml('info-template-documents'),
      fees: getTemplateHtml('info-template-fees')
    };

    const renderUserDocs = (items) => {
      const section = infoModalBody?.querySelector('[data-user-docs-section]');
      const statusEl = infoModalBody?.querySelector('[data-user-docs-status]');
      const grid = infoModalBody?.querySelector('[data-user-docs-grid]');
      if (!section || !statusEl || !grid) return;

      if (!items || !items.length) {
        statusEl.textContent = 'No approved certificates found for your login. Once a certificate is approved, a preview will appear here.';
        grid.innerHTML = '';
        return;
      }

      statusEl.textContent = '';
      grid.innerHTML = '';

      items.forEach((cert) => {
        const card = document.createElement('article');
        card.className = 'gallery-card';

        const previewUrl = cert.preview_data_url || '';
        const downloadUrl = buildApiUrl(cert.download_url);
        const issuedOn = cert.issued_on ? formatDate(cert.issued_on) : 'Awaiting issuance';

        const typeLabelMap = {
          community: 'Community Certificate',
          income: 'Income Certificate',
          nativity: 'Nativity Certificate',
          obc: 'OBC Certificate',
          'first-graduate': 'First Graduate Certificate',
          birth: 'Birth Certificate'
        };
        const typeLabel = typeLabelMap[cert.certificate_type] || (cert.certificate_type || '').toUpperCase();

        card.innerHTML = `
          <div class="gallery-media">
            ${previewUrl 
              ? `<img src="${previewUrl}" alt="${typeLabel}" loading="lazy" />`
              : `<div class="gallery-loading">Preview not available, use Download.</div>`}
          </div>
          <div class="gallery-details">
            <h4>${typeLabel}</h4>
            <p class="gallery-meta">
              <span>Tracking ID:</span>
              <strong>${cert.application_id}</strong>
            </p>
            <p class="gallery-meta">
              <span>Issued:</span>
              <strong>${issuedOn}</strong>
            </p>
            <div class="gallery-actions">
              <a href="${downloadUrl}" class="btn-secondary" target="_blank" rel="noopener">
                Download / பதிவிறக்க
              </a>
            </div>
          </div>
        `;

        grid.appendChild(card);
      });
    };

    const loadUserDocs = async () => {
      const section = infoModalBody?.querySelector('[data-user-docs-section]');
      const statusEl = infoModalBody?.querySelector('[data-user-docs-status]');
      const grid = infoModalBody?.querySelector('[data-user-docs-grid]');
      if (!section || !statusEl || !grid) return;

      const loginId = storage.get('loginId');
      if (!loginId) {
        statusEl.textContent = 'Login is required to view your submitted certificates.';
        grid.innerHTML = '';
        return;
      }

      statusEl.textContent = 'Loading your certificates...';
      grid.innerHTML = '';

      try {
        const response = await fetch(buildApiUrl(ENDPOINTS.CERTIFICATE_GALLERY), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ login_id: loginId })
        });

        const data = await response.json();
        if (!response.ok) {
          throw new Error(data.detail || 'Failed to load certificates');
        }

        renderUserDocs(data.certificates || []);
      } catch (error) {
        statusEl.textContent = `Error: ${error.message}`;
        grid.innerHTML = '';
      }
    };

    const openInfoModal = (type) => {
      if (!infoModal || !infoModalBody) return;
      const content = infoContent[type];
      if (!content) return;

      infoModalBody.innerHTML = content;

      if (type === 'documents') {
        // After base content is set, load user-specific certificate previews
        loadUserDocs();
      }

      infoModal.classList.add('visible');
      document.body.classList.add('modal-open');
    };

    const closeInfoModal = () => {
      if (!infoModal) return;
      infoModal.classList.remove('visible');
      document.body.classList.remove('modal-open');
    };

    if (closeModalBtn) {
      closeModalBtn.addEventListener('click', closeInfoModal);
    }
    if (infoModal) {
      infoModal.addEventListener('click', (event) => {
        if (event.target === infoModal) {
          closeInfoModal();
        }
      });
    }
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') {
        closeInfoModal();
      }
    });

    getElements('[data-link]').forEach((link) => {
      link.addEventListener('click', (e) => {
        const linkType = link.getAttribute('data-link');
        if (linkType === 'fees' || linkType === 'documents') {
          e.preventDefault();
          e.stopPropagation();
          e.stopImmediatePropagation();
          openInfoModal(linkType);
        }
      });
    });
  }

  // ==========================================
  // CERTIFICATE APPLICATION FORM
  // ==========================================

  function initCertificateApply() {
    const certForm = document.getElementById('certificate-form');
    if (!certForm) return;

    // Set login ID from storage
    const loginIdInput = document.getElementById('login-id-input');
    const storedLoginId = storage.get('loginId');
    if (loginIdInput && storedLoginId) {
      loginIdInput.value = storedLoginId;
    }

    const submitBtn = document.getElementById('submit-btn');
    const statusEl = document.getElementById('submit-status');

    // Validate file size before submission
    const aadharFileInput = document.getElementById('aadhar_file');
    if (aadharFileInput) {
      aadharFileInput.addEventListener('change', function(e) {
        const file = e.target.files[0];
        if (file) {
          const maxSize = 5 * 1024 * 1024; // 5MB
          if (file.size > maxSize) {
            alert('File size exceeds 5MB limit. Please upload a smaller file.');
            e.target.value = '';
            return;
          }
        }
      });
    }

    certForm.addEventListener('submit', async (e) => {
      e.preventDefault();

      if (!storedLoginId) {
        alert('Please login first / முதலில் உள்நுழையவும்');
        window.location.href = '/#login';
        return;
      }

      const certTypeInput = certForm.querySelector('[name="certificate_type"]');
      const certType = certTypeInput ? certTypeInput.value : '';

      // Validate file is selected
      const fileInput = document.getElementById('aadhar_file');
      if (!fileInput || !fileInput.files || !fileInput.files[0]) {
        statusEl.classList.remove('hidden', 'success');
        statusEl.classList.add('error');
        statusEl.textContent = 'Please upload Aadhaar document / ஆதார் ஆவணத்தை பதிவேற்றவும்';
        return;
      }

      // Additional required docs for First Graduate certificate
      if (certType === 'first-graduate') {
        const requiredIds = [
          { id: 'ration_card_file', label: 'Ration card copy' },
          { id: 'parents_education_proof_file', label: 'Parents education proof' },
          { id: 'siblings_proof_file', label: 'Siblings proof / declaration' },
          { id: 'tc_or_admission_proof_file', label: 'TC / admission proof' },
          { id: 'passport_photo_file', label: 'Passport size photo' },
        ];

        for (const item of requiredIds) {
          const input = certForm.querySelector(`#${item.id}`);
          if (!input || !input.files || !input.files[0]) {
            statusEl.classList.remove('hidden', 'success');
            statusEl.classList.add('error');
            statusEl.textContent = `Please upload ${item.label} / தயவுசெய்து ${item.label} ஐ பதிவேற்றவும்`;
            return;
          }
        }
      }

      submitBtn.disabled = true;
      submitBtn.textContent = 'Submitting... / சமர்ப்பிக்கிறது...';
      statusEl.classList.remove('hidden', 'success', 'error');
      statusEl.classList.add('info');
      statusEl.innerHTML = '<div class="loader-spinner" style="margin: 0 auto 10px;"></div><p>Uploading Aadhaar and submitting application... / ஆதாரை பதிவேற்றி விண்ணப்பத்தை சமர்ப்பிக்கிறது...</p>';

      const formData = new FormData(certForm);

      try {
        const response = await fetch(buildApiUrl(ENDPOINTS.CERTIFICATE_APPLY), {
          method: 'POST',
          body: formData
        });

        const data = await response.json();

        if (!response.ok) {
          throw new Error(data.detail || 'Application submission failed');
        }

        // Success message with tracking ID and manual verification info
        statusEl.classList.remove('info', 'error');
        statusEl.classList.add('success');
        statusEl.innerHTML = `
          <div class="success-icon">✓</div>
          <h3>Application Submitted! / விண்ணப்பம் சமர்ப்பிக்கப்பட்டது!</h3>
          <div class="success-details">
            <p><strong>Tracking ID / கண்காணிப்பு ஐடி:</strong> <span class="tracking-id">${data.application_id}</span></p>
            <p><strong>Status / நிலை:</strong> <span class="status-pending">Verification Pending / சரிபார்ப்பு நிலுவையில்</span></p>
          </div>
          <p class="success-note">
            Thank you! Your application is now queued for manual verification by our officers.
            Please allow up to 2 working days for processing. / நன்றி! உங்கள் விண்ணப்பம் கையால் சரிபார்க்கப்படுகிறது. அதிகபட்சம் 2 வேலை நாட்கள் காத்திருக்கவும்.
          </p>
          <p class="redirect-note">Redirecting to dashboard... / டாஷ்போர்டுக்கு திருப்புகிறது...</p>
        `;
        
        // Scroll to success message
        statusEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
        
        // Redirect to dashboard after 4 seconds
        setTimeout(() => {
          window.location.href = '/certificate/dashboard';
        }, 4000);

      } catch (error) {
        statusEl.classList.remove('info', 'success');
        statusEl.classList.add('error');
        statusEl.innerHTML = `
          <div class="error-icon">✗</div>
          <h3>Submission Failed / சமர்ப்பிப்பு தோல்வியடைந்தது</h3>
          <p><strong>Error / பிழை:</strong> ${error.message}</p>
          <p>Please check your details and try again. / உங்கள் விவரங்களைச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.</p>
        `;
        submitBtn.disabled = false;
        submitBtn.textContent = 'Submit Application / விண்ணப்பத்தை சமர்ப்பிக்க';
        
        // Scroll to error message
        statusEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    });
  }

  // ==========================================
  // CERTIFICATE DASHBOARD
  // ==========================================

  function initCertificateDashboard() {
    const dashboard = document.querySelector('.certificate-dashboard');
    if (!dashboard) return;

    const loadingState = document.getElementById('loading-state');
    const emptyState = document.getElementById('empty-state');
    const applicationsList = document.getElementById('applications-list');
    const refreshBtn = document.getElementById('refresh-btn');
    const gallerySection = document.getElementById('certificate-gallery');
    const galleryGrid = document.getElementById('gallery-grid');
    const galleryEmpty = document.getElementById('gallery-empty');
    const galleryPlaceholderData = 'data:image/svg+xml;utf8,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="320" height="200"><rect width="320" height="200" fill="#f4f6f8"/><text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" fill="#94a3b8" font-family="Arial, sans-serif" font-size="16">Preview not available</text></svg>');

    const loadApplications = async (silent = false) => {
      const loginId = storage.get('loginId');
      
      if (!loginId) {
        emptyState.classList.remove('hidden');
        emptyState.innerHTML = '<p>Please login to view applications. / விண்ணப்பங்களைக் காண உள்நுழையவும்.</p><a href="/#login" class="btn-primary">Login / உள்நுழை</a>';
        return;
      }

      // Only show loading spinner on initial load, not on auto-refresh
      if (!silent) {
        loadingState.classList.remove('hidden');
        emptyState.classList.add('hidden');
      }
      
      // Don't clear list on silent refresh to avoid flickering
      if (!silent) {
        applicationsList.innerHTML = '';
      }

      try {
        const response = await fetch(buildApiUrl(ENDPOINTS.CERTIFICATE_STATUS), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ login_id: loginId })
        });

        const data = await response.json();

        if (!response.ok) {
          throw new Error(data.detail || 'Failed to load applications');
        }

        loadingState.classList.add('hidden');

        if (!data.applications || data.applications.length === 0) {
          emptyState.classList.remove('hidden');
          emptyState.innerHTML = '<p>No applications found. / விண்ணப்பங்கள் எதுவும் கிடைக்கவில்லை.</p><a href="/certificates" class="btn-primary">Apply Now / இப்போது விண்ணப்பிக்க</a>';
          return;
        }

        // Clear list before updating (for silent refresh)
        applicationsList.innerHTML = '';
        
        data.applications.forEach((app) => {
          const appCard = createApplicationCard(app);
          applicationsList.appendChild(appCard);
        });

      } catch (error) {
        if (!silent) {
          loadingState.classList.add('hidden');
          applicationsList.innerHTML = `<div class="error-message">Error: ${error.message} / பிழை: ${error.message}</div>`;
        }
      }
    };

    const renderGallery = (items) => {
      if (!gallerySection || !galleryGrid) return;

      if (!items.length) {
        galleryGrid.innerHTML = '';
        if (galleryEmpty) {
          galleryEmpty.classList.remove('hidden');
        }
        return;
      }

      if (galleryEmpty) {
        galleryEmpty.classList.add('hidden');
      }

      galleryGrid.innerHTML = '';
      items.forEach((item) => {
        const card = document.createElement('article');
        card.className = 'gallery-card';
        const previewUrl = item.preview_data_url || buildApiUrl(item.download_url + '&inline=true');
        const downloadUrl = buildApiUrl(item.download_url);
        const issuedOn = item.issued_on ? formatDate(item.issued_on) : 'Awaiting issuance';

        const typeLabelMap = {
          community: 'Community Certificate / சமூகச் சான்றிதழ்',
          income: 'Income Certificate / வருமானச் சான்றிதழ்',
          nativity: 'Nativity Certificate / பிறப்புச் சான்றிதழ்',
          obc: 'OBC Certificate / பிற்படுத்தப்பட்ட வகுப்பு',
          'first-graduate': 'First Graduate Certificate / முதல் பட்டதாரி',
          birth: 'Birth Certificate / பிறப்புச் சான்றிதழ்'
        };

        const typeLabel = typeLabelMap[item.certificate_type] || item.certificate_type?.toUpperCase() || 'Certificate';

        card.innerHTML = `
          <div class="gallery-media">
            <img src="${previewUrl}"
                 alt="${typeLabel}"
                 loading="lazy"
                 onerror="this.onerror=null; this.src='${galleryPlaceholderData}'; this.classList.add('placeholder');" />
          </div>
          <div class="gallery-details">
            <h4>${typeLabel}</h4>
            <p class="gallery-meta">
              <span>Tracking ID:</span>
              <strong>${item.application_id}</strong>
            </p>
            <p class="gallery-meta">
              <span>Issued:</span>
              <strong>${issuedOn}</strong>
            </p>
            <div class="gallery-actions">
              <a href="${downloadUrl}" class="btn-secondary" target="_blank" rel="noopener">
                Download / பதிவிறக்க
              </a>
            </div>
          </div>
        `;
        galleryGrid.appendChild(card);
      });
    };

    const loadGallery = async (silent = false) => {
      if (!gallerySection || !galleryGrid) return;
      const loginId = storage.get('loginId');
      if (!loginId) {
        gallerySection.classList.add('hidden');
        return;
      }

      gallerySection.classList.remove('hidden');
      if (!silent) {
        galleryGrid.innerHTML = '<div class="gallery-loading">Loading issued certificates...</div>';
        if (galleryEmpty) {
          galleryEmpty.classList.add('hidden');
        }
      }

      try {
        const response = await fetch(buildApiUrl(ENDPOINTS.CERTIFICATE_GALLERY), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ login_id: loginId })
        });

        const data = await response.json();
        if (!response.ok) {
          throw new Error(data.detail || 'Failed to load issued certificates');
        }

        renderGallery(data.certificates || []);
      } catch (error) {
        galleryGrid.innerHTML = `<div class="error-message small">Error: ${error.message}</div>`;
      }
    };

    const createApplicationCard = (app) => {
      const card = document.createElement('div');
      card.className = 'application-card';
      
      const statusClass = app.status === 'approved' ? 'approved' : 
                         app.status === 'rejected' ? 'rejected' : 
                         app.status === 'processing' ? 'processing' : 'pending';

      const createdDate = new Date(app.created_at).toLocaleDateString('en-IN', {
        day: '2-digit',
        month: 'short',
        year: 'numeric'
      });

      // Format certificate type for display
      const certTypeMap = {
        'community': 'Community Certificate / சமூகச் சான்றிதழ்',
        'income': 'Income Certificate / வருமானச் சான்றிதழ்',
        'nativity': 'Nativity Certificate / பிறப்புச் சான்றிதழ்',
        'obc': 'OBC Certificate / பிற்படுத்தப்பட்ட வகுப்பு சான்றிதழ்',
        'first-graduate': 'First Graduate Certificate / முதல் பட்டதாரி சான்றிதழ்',
        'birth': 'Birth Certificate / பிறப்புச் சான்றிதழ்'
      };
      const certTypeDisplay = certTypeMap[app.certificate_type] || app.certificate_type.toUpperCase();

      // Status display text
      const statusTextMap = {
        'pending': 'Pending / நிலுவையில்',
        'processing': 'Processing / செயலாக்கப்படுகிறது',
        'approved': 'Approved / அனுமதிக்கப்பட்டது',
        'rejected': 'Rejected / நிராகரிக்கப்பட்டது'
      };
      const statusText = statusTextMap[app.status] || app.status;

      const verificationTextMap = {
        'pending': 'Pending / நிலுவையில்',
        'verified': 'Verified / சரிபார்க்கப்பட்டது',
        'rejected': 'Rejected / நிராகரிக்கப்பட்டது'
      };
      const verificationText = verificationTextMap[app.verification_status] || app.verification_status;

      // Time remaining calculation (in minutes for demo)
      const canDownload = app.can_download || (app.is_completed && app.status === 'approved');
      const isRejected = app.status === 'rejected' || app.verification_status === 'rejected';
      const isVerificationPending = !canDownload && !isRejected;
      const verificationStateMap = {
        pending: 'DB Verification Pending / தரவுத்தள சரிபார்ப்பு நிலுவையில்',
        processing: 'DB Verification In Progress / தரவுத்தள சரிபார்ப்பு நடைபெறுகிறது',
        verified: 'DB Verification Complete / சரிபார்ப்பு நிறைவு',
        approved: 'Approved / அனுமதிக்கப்பட்டது',
        rejected: 'Rejected / நிராகரிக்கப்பட்டது'
      };
      const verificationState = verificationStateMap[app.verification_status] || verificationStateMap.pending;
      
      card.innerHTML = `
        <div class="app-card-header">
          <div>
            <h3>${certTypeDisplay}</h3>
            <p class="app-id">
              <strong>Tracking ID / கண்காணிப்பு ஐடி:</strong> 
              <span class="tracking-id-display">${app.application_id}</span>
            </p>
          </div>
          <span class="status-badge ${statusClass}">${statusText}</span>
        </div>
        <div class="app-card-body">
          <div class="app-info-row">
            <span class="info-label">Submitted / சமர்ப்பிக்கப்பட்டது:</span>
            <span class="info-value">${createdDate}</span>
          </div>
          <div class="app-info-row">
            <span class="info-label">Verification Status / சரிபார்ப்பு நிலை:</span>
            <span class="info-value">${verificationText}</span>
          </div>
          <div class="app-info-row">
            <span class="info-label">Status / நிலை:</span>
            <span class="info-value" style="font-weight: 700;">
              ${app.status === 'pending' 
                ? '<span style="color: var(--saffron-dark);">Pending / நிலுவையில்</span>'
                : app.status === 'approved'
                ? '<span style="color: var(--green);">Approved / அனுமதிக்கப்பட்டது</span>'
                : app.status === 'processing'
                ? '<span style="color: var(--navy);">Processing / செயலாக்கப்படுகிறது</span>'
                : app.status === 'rejected'
                ? '<span style="color: #d32f2f;">Rejected / நிராகரிக்கப்பட்டது</span>'
                : `<span>${app.status}</span>`}
            </span>
          </div>
          <div class="app-info-row">
            <span class="info-label">DB Verification / தரவுத்தள சரிபார்ப்பு:</span>
            <span class="info-value" style="font-weight: 700;">
              ${verificationState}
            </span>
          </div>
          <div class="app-info-row">
            <span class="info-label">Next Step / அடுத்த படி:</span>
            <span class="info-value">
              ${canDownload
                ? '<span style="color: var(--green); font-weight: 700;">✓ Ready for Download / பதிவிறக்க தயார்</span>'
                : isRejected
                ? '<span style="color: #d32f2f; font-weight: 700;">Application Rejected / விண்ணப்பம் நிராகரிக்கப்பட்டது</span>'
                : '<span style="color: var(--navy); font-weight: 700;">Awaiting verification. Download option will appear automatically. / சரிபார்ப்பு காத்திருக்கிறது</span>'}
            </span>
          </div>
          ${app.completion_date 
            ? `<div class="app-info-row">
                <span class="info-label">Completed On / நிறைவு செய்யப்பட்ட தேதி:</span>
                <span class="info-value">${new Date(app.completion_date).toLocaleDateString('en-IN', {day: '2-digit', month: 'short', year: 'numeric'})}</span>
               </div>`
            : ''}
          ${app.verification_notes ? `<div class="app-notes">${app.verification_notes}</div>` : ''}
          ${canDownload 
            ? `<div class="app-card-actions">
                <button class="btn-primary download-cert-btn" data-application-id="${app.application_id}">
                  Download Certificate / சான்றிதழை பதிவிறக்க
                </button>
              </div>`
            : ''}
        </div>
      `;
      
      // Add download button event listener after card is created
      if (canDownload) {
        const downloadBtn = card.querySelector('.download-cert-btn');
        if (downloadBtn) {
          downloadBtn.addEventListener('click', async function(e) {
            e.preventDefault();
            const appId = this.getAttribute('data-application-id');
            const loginId = storage.get('loginId');
            
            if (!appId || !loginId) {
              alert('Error: Missing application information / பிழை: விண்ணப்ப தகவல் கிடைக்கவில்லை');
              return;
            }
            
            // Disable button during download
            this.disabled = true;
            const originalText = this.textContent;
            this.textContent = 'Downloading... / பதிவிறக்குகிறது...';
            
            try {
              const downloadUrl = buildApiUrl(`/api/certificate/download/${appId}?login_id=${encodeURIComponent(loginId)}`);
              
              // Fetch the certificate file
              const response = await fetch(downloadUrl);
              
              if (!response.ok) {
                const errorData = await response.json().catch(() => ({ detail: 'Download failed' }));
                throw new Error(errorData.detail || 'Download failed');
              }
              
              // Get blob from response
              const blob = await response.blob();
              
              // Determine file extension based on content type
              const contentType = response.headers.get('content-type') || '';
              let extension = '.pdf';
              if (contentType.includes('html')) {
                extension = '.html';
              }
              
              // Get filename from Content-Disposition header or use default
              let filename = `${appId}_certificate${extension}`;
              const contentDisposition = response.headers.get('content-disposition');
              if (contentDisposition) {
                const match = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
                if (match && match[1]) {
                  filename = match[1].replace(/['"]/g, '');
                }
              }
              
              // Create download link
              const url = window.URL.createObjectURL(blob);
              const link = document.createElement('a');
              link.href = url;
              link.download = filename;
              link.style.display = 'none';
              document.body.appendChild(link);
              link.click();
              
              // Clean up after a delay
              setTimeout(() => {
                document.body.removeChild(link);
                window.URL.revokeObjectURL(url);
              }, 100);
              
              // Show success message
              alert('Certificate downloaded successfully! / சான்றிதழ் வெற்றிகரமாக பதிவிறக்கப்பட்டது!');
              
              // Re-enable button after short delay
              setTimeout(() => {
                this.disabled = false;
                this.textContent = originalText;
              }, 1500);
              
            } catch (error) {
              alert(`Download failed: ${error.message} / பதிவிறக்கம் தோல்வியடைந்தது: ${error.message}`);
              this.disabled = false;
              this.textContent = originalText;
            }
          });
        }
      }

      return card;
    };

    if (refreshBtn) {
      refreshBtn.addEventListener('click', () => {
        loadApplications();
        loadGallery();
      });
    }
    
    // Auto-refresh every 5 seconds to pull latest verification status (silent mode)
    let autoRefreshInterval;
    const startAutoRefresh = () => {
      if (autoRefreshInterval) clearInterval(autoRefreshInterval);
      autoRefreshInterval = setInterval(() => {
        loadApplications(true); // Silent refresh - no console logs, no loading spinner
        loadGallery(true);
      }, 5000); // Refresh every 5 seconds
    };
    
    // Start auto-refresh
    startAutoRefresh();
    
    // Initial load
    loadApplications();
    loadGallery();
  }
})();