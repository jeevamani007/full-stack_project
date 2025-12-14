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
  
  const ENDPOINTS = {
    REGISTER: '/api/register',
    LOGIN: '/auth/login',
    VERIFY_OTP: '/auth/verify-otp',
    CHAT: '/chat',
    STREAM: '/stream',
    LOGIN_URL: 'https://www.tnesevai.tn.gov.in/'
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
    if (!domCache.has(`${selector}:all`)) {
      domCache.set(`${selector}:all`, document.querySelectorAll(selector));
    }
    return domCache.get(`${selector}:all`);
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

  document.addEventListener('DOMContentLoaded', () => {
    initSmoothScroll();
    initLoginPanel();
    initRegistrationForm();
    initStream();
    initChat();
    initProfile();
  });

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
        
        setStatus('OTP verified! Opening e-Sevai…', 'success');
        otpRequested = false;
        loginSessionId = null;
        
        setTimeout(() => {
          window.open(ENDPOINTS.LOGIN_URL, '_blank', 'noopener,noreferrer');
        }, 500);
        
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
      submitButton: form.querySelector('[data-submit-text]')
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
      if (elements.submitButton) elements.submitButton.disabled = true;

      const payload = {
        full_name: values.fullName,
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
        if (elements.submitButton) elements.submitButton.disabled = false;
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
      sendButton.textContent = 'Sending…';
      sendButton.disabled = true;

      const typingBubble = document.createElement('div');
      typingBubble.className = 'chat-bubble assistant typing';
      typingBubble.textContent = 'Typing…';
      windowEl.appendChild(typingBubble);

      try {
        const response = await fetch(buildApiUrl(ENDPOINTS.CHAT), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            message: text,
            history: messages.slice(-6)
          })
        });

        if (!response.ok) {
          throw new Error('Assistant unavailable');
        }

        const data = await response.json();
        
        if (!data.reply) {
          throw new Error('Empty response');
        }

        typingBubble.remove();
        appendMessage('assistant', data.reply);
        messages.push({ role: 'assistant', content: data.reply });
        
      } catch (error) {
        typingBubble.remove();
        setError(error.message);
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
})();