# Python for cybersecurity

Learn Python by reading and running small scripts, then use it for security work. This repository has more than 120 scripts. It starts with the basics, moves on to everyday automation, and finishes with practical security scripts: finding leaked secrets, analyzing logs, checking JWTs and certificates, and spotting risky code.

It is for beginners in Python who want to work in cybersecurity. If you already know some Python, go straight to the [security scripts](https://github.com/jassics/python-for-cybersecurity/tree/master/security_scripts). [Contributions](https://github.com/jassics/python-for-cybersecurity/blob/master/CONTRIBUTING.md) are welcome.

## What is in this repository

| Folder | What you learn |
| --- | --- |
| [`basic_concepts`](https://github.com/jassics/python-for-cybersecurity/tree/master/basic_concepts) | Numbers, strings, loops, data structures, functions, files, regex, classes and modules |
| [`exercises`](https://github.com/jassics/python-for-cybersecurity/tree/master/exercises) | Short problems such as prime numbers, two sum and an in-memory database |
| [`real_world_examples`](https://github.com/jassics/python-for-cybersecurity/tree/master/real_world_examples) | Everyday automation: link extraction, passwords and OTPs, PDFs, QR codes, speech and images |
| [`security_scripts`](https://github.com/jassics/python-for-cybersecurity/tree/master/security_scripts) | 14 tested scripts for log analysis, secrets, JWTs, TLS, phishing links, code review and more, with no packages to install |
| [`web_security`](https://github.com/jassics/python-for-cybersecurity/tree/master/web_security) | HTTP header checks, port scanning with Nmap and Burp Suite extensions |
| [`cryptography`](https://github.com/jassics/python-for-cybersecurity/tree/master/cryptography) | Encrypting and decrypting a message with Fernet |
| [`projects`](https://github.com/jassics/python-for-cybersecurity/tree/master/projects) | Two larger apps: a GitHub bot and a music player |

## Start here

```bash
git clone https://github.com/jassics/python-for-cybersecurity.git
cd python-for-cybersecurity
python3 basic_concepts/0-hello-world.py
```

Then try some security scripts. They need Python 3.9 or later and no extra packages:

```bash
cd security_scripts
python3 sql_injection_demo.py
python3 ssh_bruteforce_detector.py sample_data/auth.log
python3 secrets_finder.py sample_data/leaky_config.txt
```

**Only scan systems you own or have written permission to test.**

## Prerequisites
1. Python 3.x preferably > 3.7
2. Mostly pip would be installed with Python package, if not then install pip separately.
3. git is installed, and you know the basics of git commands.
4. Have access to the terminal/command line
5. You know basic concepts of any programming language, it not mandatory, though

## Helpful Resources
### Books
1. Learning Python
2. Programming Python
3. Head First Python
4. Fluent Python
5. Learn Python3 the hard way
6. Automate the boring stuff with Python
7. Python Cookbook
8. Python Crash Course
9. Effective Python
10. Modern Python Cookbook

### Articles/Blogs

### Videos (Youtube mainly)
[Flexmind Channel's Python Videos Playlist](https://youtube.com/playlist?list=PLRTsCutScZnwoFVqkk630BLBGMCIsj426)

### Online Courses (Free or Paid)
1. [Python for Everybody Specialization](https://www.coursera.org/specializations/python)
2. [Python3 Programming Specialization](https://www.coursera.org/specializations/python-3-programming)
3. [Crash Course on Python by Google](https://www.coursera.org/learn/python-crash-course)

## ToDo List
- [ ] Add examples for all basic concepts :star:
- [ ] Add at least 20 simple exercises similar to hackerrank or hackerearth :fire:
- [ ] Add at least 20 common real-world examples :sunglasses:
- [ ] Add 3-5 real-world examples for ML & DS :sparkles: 
- [ ] Add 3-5 real-world examples for Web Development :globe_with_meridians:
- [ ] Add 3-5 real-world examples for AWS :cloud:
- [ ] Add 3-5 real-world examples for CyberSecurity :smiling_imp:
- [ ] Add a basic tutorial page using the cybercloud.guru domain :sunglasses:

## Troubleshoot
- You should be using Python 3.x, preferably > 3.9
- Check python version `python --version`
- Similarly, check pip version `pip --version`. It should point to Python3.x
- If you get the module name not found error, try to install that named module as `pip install module-name`
- If you are getting any other error, mail me. I would add those steps here.
- for tkinter to work in macOS, you need to run `brew install python-tk`
- If speech recognition is not working, try `pip3 install SpeechRecognition` and `pip3 install pyaudio`
- distutils module stopped working in python3.12

## Contact(s)/ Contributor(s)
1. Sanjeev Jaiswal
2. Deepraj Baidya

## About the author

Created by [Sanjeev Jaiswal](https://sanjeevjaiswal.com), an independent [security advisor for startups](https://sanjeevjaiswal.com/startup-security-advisor/). Connect on [LinkedIn](https://www.linkedin.com/in/jassics/).
