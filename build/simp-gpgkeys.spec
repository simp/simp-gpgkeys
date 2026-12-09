%{lua:
--
-- When building the RPM, declare macro 'pup_module_info_dir' with the path to
-- the top-level project directory.  This directory should contain the
-- following items:
--   * 'build' directory
--   * 'README.md' file
--
package_release = '1'
local potential_src_dirs = {
  rpm.expand('%{pup_module_info_dir}'),
  rpm.expand('%{_sourcedir}'),
  posix.getcwd(),
}
local src_dir = "\0"

for _k,dir in pairs(potential_src_dirs) do
  if (posix.stat(dir .. '/build', 'type') == 'directory') and (posix.stat(dir .. '/README.md', 'type') == 'regular') then
    src_dir = dir
    break
  end
end

if src_dir == "\0" then
  error(
    "FATAL: Cannot determine RPM project's src_dir!\n" ..
    "\t* Paths tried: '" .. table.concat(potential_src_dirs, "', '") .."\n" ..
    "\t* PROTIP: Declare macro %pup_module_info_dir\n"
  )
end

-- Snag the RPM-specific items out of the 'build/rpm_metadata' directory
rel_file = (io.open(src_dir .. "/build/rpm_metadata/release", "r") or io.open(src_dir .. "/release", "r"))
if rel_file then
  for line in rel_file:lines() do
    if not (line:match("^%s*#") or line:match("^%s*$")) then
      package_release = line
      break
    end
  end
end
}

Summary: GPGKEYS
Name: simp-gpgkeys
Version: 5.0.0
Release: %{lua: print(package_release)}%{?dist}
License: Public Domain
Group: Applications/System
Source: %{name}-%{version}-%{release}.tar.gz
Buildroot: %{_tmppath}/%{name}-%{version}-%{release}-buildroot
Buildarch: noarch
Recommends: openvox-agent

Prefix: %{_datadir}/simp/GPGKEYS

%description
A collection of GPG Keys Required for SIMP to function properly.

All keys copyright their respective owners.

%prep
%setup -q

%build

%install
[ "%{buildroot}" != "/" ] && rm -rf %{buildroot}

# Make your directories here.
mkdir -p %{buildroot}/%{_sysconfdir}/pki/rpm-gpg
mkdir -p %{buildroot}/%{prefix}

# Now install the files.
cp GPGKEYS/RPM-GPG-KEY-openvox %{buildroot}/%{_sysconfdir}/pki/rpm-gpg
cp GPGKEYS/RPM-GPG-KEY-SIMP* %{buildroot}/%{_sysconfdir}/pki/rpm-gpg
cp GPGKEYS/* %{buildroot}/%{prefix}

%clean
[ "%{buildroot}" != "/" ] && rm -rf %{buildroot}

%files
%defattr(0644,root,root,0755)
%{_sysconfdir}/pki/rpm-gpg
%{prefix}

%post
#!/bin/bash

# If we're a SIMP server, place the keys into the appropriate web directory
if [ -d '/var/www/yum/SIMP' ]; then
  dir='/var/www/yum/SIMP/GPGKEYS'
  if [ ! -d $dir ]; then
    mkdir -p -m 0755 "${dir}"
  fi
  cp %{prefix}/RPM-GPG-KEY* "${dir}"

  # Get rid of any files that are present that aren't in the new directory.
  # Ensure that we don't have issues with operations in progress.
  old_key_list=`mktemp --suffix=.simp_gpgkeys`
  new_key_list=`mktemp --suffix=.simp_gpgkeys`

  find "${dir}" -name "RPM-GPG-KEY*" -maxdepth 1 -printf "%f\n" | sort -u > $old_key_list
  find "%{prefix}" -name "RPM-GPG-KEY*" -maxdepth 1 -printf "%f\n" | sort -u > $new_key_list

  for file in `comm -23 $old_key_list $new_key_list`; do
    if [ -f "${dir}/${file}" ]; then
      rm -f "${dir}/${file}"
    fi
  done

  if [ -f $old_key_list ]; then
    rm -f $old_key_list
  fi

  if [ -f $new_key_list ]; then
    rm -f $new_key_list
  fi

  # Link system GPG keys into SIMP repo
  os_id=`. /etc/os-release && echo "${ID}"`
  case "${os_id}" in
    rhel)      search_string='.*redhat.*release.*' ;;
    centos)    search_string='.*/RPM-GPG-KEY-(CentOS-[[:digit:]]+|centosofficial.*)' ;;
    rocky)     search_string='.*/RPM-GPG-KEY-(Rocky-[[:digit:]]+|rockyofficial)' ;;
    almalinux) search_string='.*/RPM-GPG-KEY-AlmaLinux(-[[:digit:]]+)?' ;;
    ol)        search_string='.*/RPM-GPG-KEY-oracle' ;;
    *)         search_string='' ;;
  esac
  if [ -n "$search_string" ]; then
    for file in `find /etc/pki/rpm-gpg/ -regextype posix-extended -regex "${search_string}"`; do
      cp ${file} ${dir}
    done
  fi
  # Ensure GPG permissions
  chown -R root:48 ${dir}
  find ${dir} -type f -exec chmod 640 {} +
fi

%changelog
* Wed Dec 09 2026 Steven Pritchard <steve@sicura.us> - 5.0.0-1
- BREAKING: Remove the Puppet keys RPM-GPG-KEY-puppet,
  RPM-GPG-KEY-puppet-20250406 and RPM-GPG-KEY-puppetlabs. SIMP 7 uses
  OpenVox, whose key is RPM-GPG-KEY-openvox. After the upgrade, a SIMP
  server no longer serves the Puppet keys from /var/www/yum/SIMP/GPGKEYS.
- BREAKING: Replace RPM-GPG-KEY-PGDG-94 with RPM-GPG-KEY-PGDG, the key
  that signs the current PostgreSQL (PGDG) RPM repositories for EL8, EL9
  and EL10 (fingerprint D4BF 08AE 67A0 B4C7 A1DB  CCD2 40BC A2B4 08B4 0D20)
- Update RPM-GPG-KEY-CentOS-8 and RPM-GPG-KEY-redhat-release to their
  upstream copies with SHA-256 self-signatures. The keys are unchanged,
  but EL10's rpm now imports them.
- Recommend openvox-agent instead of puppet-agent

* Sun Dec 06 2026 Steven Pritchard <steve@sicura.us> - 4.0.3-1
- Use the release number from `build/rpm_metadata/release`, so RPM rebuilds
  get a new release instead of replacing the published RPMs

* Fri Dec 04 2026 Steven Pritchard <steve@sicura.us> - 4.0.2-1
- Fix the RPM build. 4.0.1 was never built, because the spec still
  copied the removed RPM-GPG-KEY-SICURA-CE-RELEASE key; 4.0.2 is the
  first release with the changes listed under 4.0.1

* Thu Dec 03 2026 Steven Pritchard <steve@sicura.us> - 4.0.1-1
- Add RPM-GPG-KEY-SIMP-7, the SIMP 7 release signing key
  (fingerprint 9009 9AA7 6586 505C D312  674A D5D4 4528 71FB 0046)
- Remove the expired RPM-GPG-KEY-SIMP-6 (expired 2024-03-25) and
  RPM-GPG-KEY-SICURA-CE-RELEASE (expired 2025-04-18) keys

* Wed Nov 25 2026 Hazel Caballero <hazel@sicura.us> - 4.0.0-1
- Add the OpenVox, EPEL 9 and EPEL 10 keys. The OpenVox key is also
  installed in /etc/pki/rpm-gpg.
- BREAKING: Remove the EL7-only CentOS-7 and EPEL-7 keys. After the upgrade,
  a SIMP server no longer serves them from /var/www/yum/SIMP/GPGKEYS.
- Copy the OS release keys into /var/www/yum/SIMP/GPGKEYS on AlmaLinux,
  Rocky Linux, Oracle Linux and CentOS Stream, not just RHEL and CentOS.
- Identify the OS from /etc/os-release, so copying the OS release keys no
  longer needs facter.

* Fri May 06 2022 Trevor Vaughan <tvaughan@sicura.us> - 3.2.0-1
- Remove EL6 keys
- Update the Red Hat key

* Wed Oct 06 2021 Trevor Vaughan <tvaughan@onyxpoint.com> - 3.1.5-1
- Work around missing 'Provides: facter' in puppet 7+

* Tue Oct 05 2021 Trevor Vaughan <tvaughan@onyxpoint.com> - 3.1.4-1
- Ensusure that packages are not removed on EL8 when this package is uninstalled

* Thu Jul 15 2021 Brandon Riden <brandon.riden@onyxpoint.com> - 3.1.3-1
- Add the new Puppet GPG key

* Thu Apr 22 2021 Jeanne Greulich <jeanne.greulich@gmail.com> - 3.1.2-1
- Fixed a bug where the GPG keys were copied into /var/www/yum/SIMP/GPGKEYS/
  during the post install, even if /var/www/yum/SIMP/ did not exist.
- Fixed a bug where the copy of the GPG keys into /var/www/yum/SIMP/GPGKEYS/
  during the post install failed, when /var/www/yum/SIMP/ existed but
  /var/www/yum/SIMP/GPGKEYS/ did not exist.

* Tue Dec 17 2019 Jeanne Greulich <jeanne.greulich@gmail.com> - 3.1.1-0
- Added the CentOS8 and EPEL 8 GPGkeys

* Tue Apr 09 2019 Joseph Sharkey <shark.bruhaha@gmail.com> - 3.1.0-0
- Removed Elastic-search and Grafana GPG keys

* Mon Sep 17 2018 Brandon Riden <brandon.riden@onyxpoint.com> - 3.0.4-0
- Update SIMP-6 Release Key to include new signatures

* Fri Sep 22 2017 Liz Nemsick <lnemsick.simp@gmail.com> - 3.0.3-0
- Fix changelog/version mismatch which resulted in the release of
  a 3.0.2 tag for which the RPM version was actually 3.0.3.

* Wed Aug 23 2017 Nick Markowski <nmarkowski@keywcorp.com> - 3.0.2-0
- Removed postun section, which removed all keys from /var/www/yum/SIMP/GPGKEYS
  on upgrade.

* Mon Aug 21 2017 Liz Nemsick <lnemsick.simp@gmail.com> - 3.0.2-0
- Added the postgresql96 GPG key

* Fri Jun 09 2017 Nick Miller <nick.miller@onyxpoint.com> - 3.0.2-0
- simp-gpgkeys is now its own module
- Added a yaml file with a download source and a fingerprint to check cert integrity
  - And a travis file to check them

* Thu Mar 09 2017 Trevor Vaughan <tvaughan@onyxpoint.com> - 3.0.1-0
- Added the updated Grafana GPG key and renamed the old one to note its legacy
  status

* Fri Feb 24 2017 Trevor Vaughan <tvaughan@onyxpoint.com> - 3.0.0-1
- Only copy in the SIMP and Puppet GPG keys into the system trust chain.
  Copying more than that is too presumptive.
- Removed the 'dist' qualifier from the version since it was determined that
  the public GPG keys are OK to be common across all releases.

* Tue Feb 14 2017 Nick Miller <nick.miller@onyxpoint.com> - 3.0.0-0
- Added new puppet gpg key from http://yum.puppetlabs.com/RPM-GPG-KEY-puppet
- Ensure facter is in $PATH during post install

* Tue Oct 27 2015 Trevor Vaughan <tvaughan@onyxpoint.com> - 2.0.0-3
- Fixed some logic bugs in the %postinstall script

* Tue Jul 28 2015 Trevor Vaughan <tvaughan@onyxpoint.com> - 2.0.0-2
- Now install the GPG keys to /usr/share/simp/GPGKEYS and /etc/pki/rpm-gpg
- Copy the keys into the SIMP default web dirs if they exist and be sure to
  clean up after ourselves in the future.

* Sat Jun 27 2015 Trevor Vaughan <tvaughan@onyxpoint.com> - 2.0.0-1
- Added the OS version to differentiate between the versions.

* Mon May 25 2015 Trevor Vaughan <tvaughan@onyxpoint.com> - 2.0.0-0
- Initial Public Release
