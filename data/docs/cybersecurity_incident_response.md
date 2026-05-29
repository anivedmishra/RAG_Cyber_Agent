# Cybersecurity Incident Response and Data Protection

## 1. What is a Cybersecurity Incident?

A cybersecurity incident is any event that threatens the confidentiality, integrity, or availability of information assets. Incidents range from minor security policy violations to major breaches affecting millions of people.

Categories of incidents:
- **Data breach**: Unauthorised access to and exfiltration of sensitive data.
- **Malware infection**: A system is infected with ransomware, spyware, or other malicious software.
- **Denial of service**: A system or network is made unavailable to legitimate users.
- **Account compromise**: Unauthorised access to a user or administrator account.
- **Insider threat**: An employee or contractor misuses their access.
- **Physical security incident**: Theft or loss of a device containing sensitive data.

## 2. Incident Response Lifecycle

A structured incident response process minimises damage and recovery time. The NIST incident response lifecycle has four phases:

### Phase 1: Preparation

Preparation activities before an incident occurs:
- Develop and document an Incident Response Plan (IRP).
- Establish an Incident Response Team (IRT) with defined roles.
- Deploy security tools: SIEM, EDR, IDS/IPS, log management.
- Conduct regular incident response exercises and tabletop simulations.
- Establish communication channels and escalation procedures.
- Maintain an up-to-date asset inventory.

### Phase 2: Detection and Analysis

Identifying that an incident has occurred:
- Monitor security alerts from SIEM and EDR tools.
- Analyse logs for indicators of compromise (IOCs).
- Classify the incident severity:
  - **Critical**: Active threat causing immediate damage (active ransomware, data exfiltration in progress)
  - **High**: Significant threat requiring urgent response (compromised privileged account)
  - **Medium**: Contained threat requiring investigation (malware detected on isolated endpoint)
  - **Low**: Minor security event (policy violation, failed login attempts)

Key indicators of compromise to watch for:
- Unexpected outbound network connections
- Unusual login times or locations
- Large volumes of data being transferred
- Antivirus or security tool being disabled
- Encrypted files appearing on file shares

### Phase 3: Containment, Eradication, and Recovery

**Containment**:
- Isolate affected systems from the network immediately.
- Disable compromised accounts.
- Block malicious IP addresses and domains at the firewall.
- Preserve forensic evidence before making changes.

**Eradication**:
- Identify and remove the root cause of the incident.
- Remove malware and backdoors from affected systems.
- Close the exploited vulnerability (patch, configuration change).
- Verify no persistence mechanisms remain.

**Recovery**:
- Restore systems from clean, verified backups.
- Rebuild compromised systems if necessary.
- Reset all affected passwords and credentials.
- Gradually return systems to production with enhanced monitoring.
- Verify system integrity before declaring recovery complete.

### Phase 4: Post-Incident Activity

Learning from incidents to improve future response:
- Conduct a post-incident review (lessons learned meeting).
- Document the full incident timeline, root cause, and response actions.
- Update security controls, policies, and procedures based on findings.
- Share threat intelligence with relevant partners if appropriate.
- Report to regulators if required (e.g., GDPR, Notifiable Data Breaches scheme in Australia).

## 3. Australian Notifiable Data Breaches (NDB) Scheme

Under the Australian Privacy Act 1988, organisations covered by the Act must notify the Office of the Australian Information Commissioner (OAIC) and affected individuals when an eligible data breach occurs.

An eligible data breach occurs when:
1. There is unauthorised access to or disclosure of personal information, or personal information is lost.
2. The breach is likely to result in serious harm to the affected individuals.
3. The organisation has not been able to prevent the likely serious harm through remedial action.

Notification obligations:
- Notify the OAIC as soon as practicable after becoming aware of an eligible data breach.
- Notify affected individuals either directly or via a website statement.
- Include in the notification: the nature of the breach, what information was involved, what steps individuals should take, and contact details.

Organisations must assess a suspected breach within 30 days to determine if it is an eligible data breach.

## 4. Forensic Investigation

Digital forensics is the process of collecting, preserving, and analysing digital evidence in a way that maintains its integrity for potential legal proceedings.

Key principles:
- **Preserve evidence first**: Never work directly on original evidence — create a forensic image.
- **Document everything**: Maintain a chain of custody for all evidence collected.
- **Use validated tools**: Use forensically sound tools (e.g., FTK, Autopsy, Cellebrite).
- **Work from copies**: Analyse forensic copies, not original media.

Common forensic artefacts to investigate:
- System logs (Windows Event Logs, syslog)
- Browser history and cache
- Email artefacts
- File system metadata (creation, modification, access timestamps)
- Network traffic captures (PCAP files)
- Memory dumps (volatile data: running processes, open connections)

## 5. Vulnerability Management

Vulnerability management is the ongoing process of identifying, assessing, prioritising, and remediating security vulnerabilities in systems and software.

### 5.1 Vulnerability Scanning

Regularly scan your environment using vulnerability scanners such as:
- Nessus (commercial)
- OpenVAS (open source)
- Qualys (cloud-based)

Scan frequency:
- Internet-facing systems: weekly or continuously
- Internal systems: monthly
- After significant system changes: immediately

### 5.2 Vulnerability Scoring — CVSS

The Common Vulnerability Scoring System (CVSS) provides a standardised numerical score (0–10) for vulnerabilities:
- **Critical** (9.0–10.0): Patch immediately
- **High** (7.0–8.9): Patch within 7 days
- **Medium** (4.0–6.9): Patch within 30 days
- **Low** (0.1–3.9): Patch within 90 days
- **None** (0): No action required

### 5.3 Penetration Testing

Penetration testing (pen testing) simulates real-world attacks on your systems to identify exploitable vulnerabilities before attackers do. Types include:

- **Black box**: Tester has no prior knowledge of the environment.
- **White box**: Tester has full knowledge (source code, architecture diagrams).
- **Grey box**: Tester has partial knowledge (simulating an insider threat).

Pen testing should be performed at least annually and after significant infrastructure changes.

## 6. Security Awareness Training

Human error is involved in the majority of cybersecurity incidents. Effective security awareness training reduces this risk.

Key training topics:
- Recognising phishing and social engineering attacks
- Password hygiene and use of password managers
- Safe handling of sensitive data
- Reporting security incidents promptly
- Physical security (clean desk policy, tailgating prevention)
- Safe use of personal devices for work (BYOD policy)

Training best practices:
- Conduct training regularly — at least annually, with refreshers after incidents.
- Use simulated phishing campaigns to test and reinforce training.
- Make training interactive and relevant to employees' roles.
- Track completion rates and assessment scores.
- Update content to reflect the current threat landscape.

Metrics to measure training effectiveness:
- Phishing simulation click rates (target: below 5%)
- Incident reporting rates (higher = better awareness)
- Policy acknowledgement completion rates
- Security assessment scores over time

## 7. Zero Trust Security Model

Zero Trust is a security framework based on the principle of "never trust, always verify." It assumes that threats exist both inside and outside the traditional network perimeter.

Core principles of Zero Trust:
- **Verify explicitly**: Always authenticate and authorise based on all available data points (identity, location, device health, service/workload, data classification, anomalies).
- **Use least privilege access**: Limit user access with just-in-time and just-enough-access, risk-based adaptive policies, and data protection.
- **Assume breach**: Minimise blast radius, segment access, encrypt all sessions, and use analytics to detect threats.

Zero Trust components:
- Strong identity verification (MFA, conditional access policies)
- Device compliance checks before granting access
- Micro-segmentation of networks
- Continuous monitoring and analytics
- Data classification and protection

## 8. Cybersecurity for Remote Workers

With the rise of remote work, securing home and mobile workers is critical.

Remote work security checklist:
- Use a company-provided or company-approved VPN for all work activities.
- Ensure your home router firmware is up to date and uses WPA2/WPA3.
- Use only approved devices for work — avoid personal devices for sensitive tasks.
- Lock your screen when stepping away from your desk.
- Ensure physical privacy when handling sensitive information (use a privacy screen).
- Never leave work devices unattended in public places.
- Report lost or stolen devices to IT security immediately.
- Avoid using public USB charging stations (juice jacking risk).

## 9. Cybersecurity Glossary

- **Attack surface**: The sum of all points where an attacker could try to enter or extract data from an environment.
- **Botnet**: A network of compromised computers controlled by an attacker.
- **BYOD**: Bring Your Own Device — policy allowing employees to use personal devices for work.
- **CVE**: Common Vulnerabilities and Exposures — a database of publicly known security vulnerabilities.
- **DLP**: Data Loss Prevention — tools and policies to prevent sensitive data from leaving the organisation.
- **EDR**: Endpoint Detection and Response — security software monitoring endpoints for threats.
- **Firewall**: A network security device that monitors and controls incoming and outgoing traffic.
- **IAM**: Identity and Access Management — framework for managing digital identities and access.
- **IOC**: Indicator of Compromise — evidence that a system may have been breached.
- **MFA**: Multi-Factor Authentication — requires multiple verification methods to authenticate.
- **SIEM**: Security Information and Event Management — centralised logging and security monitoring platform.
- **SOC**: Security Operations Centre — a team monitoring and responding to security threats.
- **TTP**: Tactics, Techniques, and Procedures — how attackers plan, execute, and achieve their objectives.
- **VPN**: Virtual Private Network — encrypted tunnel protecting network traffic.
- **Zero-day**: A vulnerability unknown to the software vendor and for which no patch exists.
