# P1 Performance Center – Website p1-pforzheim.de
# Apache + PHP (für kontakt.php -> CRM). HTTPS macht der Coolify-Proxy davor.
FROM php:8.3-apache
RUN a2enmod rewrite expires deflate headers \
 && sed -i 's/AllowOverride None/AllowOverride All/' /etc/apache2/apache2.conf \
 && echo "ServerTokens Prod\nServerSignature Off" > /etc/apache2/conf-enabled/p1.conf
COPY site/ /var/www/html/
RUN chown -R www-data:www-data /var/www/html
EXPOSE 80
