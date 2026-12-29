# P1 Performance Center – Website p1-pforzheim.de
# Apache + PHP (für kontakt.php -> CRM). HTTPS macht der Coolify-Proxy davor.
# Apache läuft fest in UTC (envvars): Die zeitgesteuerte Umschaltung in site/.htaccess (Countdown bis
# 01.01.2027) rechnet damit – unabhängig davon, welche Zeitzone dem Container mitgegeben wird.
FROM php:8.3-apache
RUN a2enmod rewrite expires deflate headers \
 && sed -i 's/AllowOverride None/AllowOverride All/' /etc/apache2/apache2.conf \
 && echo "ServerTokens Prod\nServerSignature Off" > /etc/apache2/conf-enabled/p1.conf \
 && echo "export TZ=UTC" >> /etc/apache2/envvars
COPY site/ /var/www/html/
RUN chown -R www-data:www-data /var/www/html
EXPOSE 80
